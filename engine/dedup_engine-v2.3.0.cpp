#include <mpi.h>
#include <openssl/sha.h>

#include <algorithm>
#include <array>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <unordered_set>
#include <vector>
#include <thread>
#include <mutex>
#include <pthread.h>
#include <sched.h>
#include <unistd.h>

namespace {

constexpr std::size_t DEFAULT_CHUNK_SIZE = 8 * 1024;   // 8 KB
constexpr std::size_t CHUNKS_PER_RANK_PER_STEP = 512;   // Bulk distribution block size

using Digest = std::array<unsigned char, SHA256_DIGEST_LENGTH>;

struct DigestHash {
    std::size_t operator()(const Digest& d) const {
        std::size_t seed = 0;
        const uint64_t* ptr = reinterpret_cast<const uint64_t*>(d.data());
        for (int i = 0; i < 4; ++i) {
            seed ^= std::hash<uint64_t>{}(ptr[i]) + 0x9e3779b9 + (seed << 6) + (seed >> 2);
        }
        return seed;
    }
};

struct Config {
    std::string filepath;
    std::size_t chunk_size = DEFAULT_CHUNK_SIZE;
    int threads_per_rank = 4;
};

struct Metrics {
    double io_seconds = 0.0;
    double comm_seconds = 0.0;
    double hash_seconds = 0.0;
    double dht_seconds = 0.0;
    double total_seconds = 0.0;
};

Config parse_config(int argc, char** argv) {
    Config config;
    config.filepath = argv[1];
    if (argc >= 3) config.chunk_size = std::max<std::size_t>(1024, std::strtoull(argv[2], nullptr, 10));
    if (argc >= 4) config.threads_per_rank = std::max<int>(1, std::atoi(argv[3]));
    return config;
}

// Thread affinity: pin thread to a specific core
void set_thread_affinity(int rank, int thread_id, int threads_per_rank) {
    int num_cores = sysconf(_SC_NPROCESSORS_ONLN);
    if (num_cores <= 0) return;

    // Map (rank, thread_id) to a unique core, wrapping if necessary
    int core_id = (rank * threads_per_rank + thread_id) % num_cores;

    cpu_set_t cpuset;
    CPU_ZERO(&cpuset);
    CPU_SET(core_id, &cpuset);

    pthread_t current_thread = pthread_self();
    pthread_setaffinity_np(current_thread, sizeof(cpu_set_t), &cpuset);
}

// Fine-grained Pthreads Worker Function with affinity
struct WorkerArgs {
    const char* rank_buffer;
    std::size_t chunk_size;
    int total_chunks;
    int start_idx;
    int end_idx;
    std::vector<Digest>* local_digests;
    int rank;
    int thread_id;
    int threads_per_rank;
    double* thread_time;
};

void hash_worker(void* args) {
    WorkerArgs* wa = static_cast<WorkerArgs*>(args);

    // Pin thread to specific CPU core for cache locality
    set_thread_affinity(wa->rank, wa->thread_id, wa->threads_per_rank);

    double thread_start = MPI_Wtime();
    for (int i = wa->start_idx; i < wa->end_idx && i < wa->total_chunks; ++i) {
        const unsigned char* chunk_ptr = reinterpret_cast<const unsigned char*>(wa->rank_buffer + (i * wa->chunk_size));
        SHA256(chunk_ptr, wa->chunk_size, (*wa->local_digests)[i].data());
    }
    *wa->thread_time = MPI_Wtime() - thread_start;
}

// DHT partition: determine which rank owns a given digest
int dht_owner(const Digest& d, int world_size) {
    // Use first 8 bytes of digest as hash key
    uint64_t key = 0;
    std::memcpy(&key, d.data(), sizeof(uint64_t));
    return static_cast<int>(key % world_size);
}

} // namespace

int main(int argc, char** argv) {
    int provided = 0;
    // Required for hybrid environments to safely manage background Pthreads
    MPI_Init_thread(&argc, &argv, MPI_THREAD_FUNNELED, &provided);

    int rank = 0, world_size = 0;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &world_size);

    if (argc < 2) {
        if (rank == 0) std::cerr << "Usage: " << argv[0] << " <filepath> [chunk_size] [threads_per_rank]\n";
        MPI_Finalize();
        return 1;
    }

    Config config = parse_config(argc, argv);
    Metrics metrics;
    double total_start = MPI_Wtime();

    std::vector<Digest> global_digests;
    std::ifstream file;
    std::size_t file_size = 0;

    if (rank == 0) {
        file.open(config.filepath, std::ios::binary | std::ios::ate);
        if (!file) {
            std::cerr << "Cannot open file: " << config.filepath << "\n";
            MPI_Abort(MPI_COMM_WORLD, 1);
        }
        file_size = static_cast<std::size_t>(file.tellg());
        file.seekg(0, std::ios::beg);
    }

    MPI_Bcast(&file_size, 1, MPI_UNSIGNED_LONG_LONG, 0, MPI_COMM_WORLD);

    std::size_t total_chunks = (file_size + config.chunk_size - 1) / config.chunk_size;

    // Distribute multiple chunks per rank per step to amortize communication costs
    std::size_t rank_block_size = CHUNKS_PER_RANK_PER_STEP * config.chunk_size;
    std::size_t cluster_step_size = rank_block_size * world_size;

    std::vector<char> master_io_buffer;
    if (rank == 0) master_io_buffer.resize(cluster_step_size);

    std::vector<char> local_rank_buffer(rank_block_size);
    std::vector<Digest> local_step_digests(CHUNKS_PER_RANK_PER_STEP);
    std::vector<Digest> master_gather_buffer;

    if (rank == 0) master_gather_buffer.resize(CHUNKS_PER_RANK_PER_STEP * world_size);

    // Global per-rank thread timing for LIF calculation
    double global_max_thread = 0.0, global_avg_thread = 0.0;

    for (std::size_t offset = 0; offset < file_size; offset += cluster_step_size) {
        std::size_t current_step_bytes = std::min(cluster_step_size, file_size - offset);

        // 1. Coarse-grained I/O (Rank 0)
        double io_s = MPI_Wtime();
        if (rank == 0) {
            std::fill(master_io_buffer.begin(), master_io_buffer.end(), 0);
            file.read(master_io_buffer.data(), static_cast<std::streamsize>(current_step_bytes));
        }
        metrics.io_seconds += (MPI_Wtime() - io_s);

        // 2. Coarse-grained Network Scatter
        double comm_s = MPI_Wtime();
        MPI_Scatter(rank == 0 ? master_io_buffer.data() : nullptr, static_cast<int>(rank_block_size), MPI_CHAR,
                    local_rank_buffer.data(), static_cast<int>(rank_block_size), MPI_CHAR,
                    0, MPI_COMM_WORLD);
        metrics.comm_seconds += (MPI_Wtime() - comm_s);

        // 3. Fine-grained Intra-node Parallel Processing (Pthreads with affinity)
        double hash_s = MPI_Wtime();
        std::vector<std::thread> workers;
        std::vector<WorkerArgs> worker_args(config.threads_per_rank);
        std::vector<double> thread_times(config.threads_per_rank, 0.0);
        int chunks_to_process = static_cast<int>(CHUNKS_PER_RANK_PER_STEP);
        int chunks_per_thread = (chunks_to_process + config.threads_per_rank - 1) / config.threads_per_rank;

        // Reset local digest cache
        std::fill(local_step_digests.begin(), local_step_digests.end(), Digest{0});

        for (int t = 0; t < config.threads_per_rank; ++t) {
            int start_chunk = t * chunks_per_thread;
            int end_chunk = std::min(start_chunk + chunks_per_thread, chunks_to_process);
            if (start_chunk < chunks_to_process) {
                worker_args[t].rank_buffer = local_rank_buffer.data();
                worker_args[t].chunk_size = config.chunk_size;
                worker_args[t].total_chunks = chunks_to_process;
                worker_args[t].start_idx = start_chunk;
                worker_args[t].end_idx = end_chunk;
                worker_args[t].local_digests = &local_step_digests;
                worker_args[t].rank = rank;
                worker_args[t].thread_id = t;
                worker_args[t].threads_per_rank = config.threads_per_rank;
                worker_args[t].thread_time = &thread_times[t];

                workers.emplace_back(hash_worker, static_cast<void*>(&worker_args[t]));
            }
        }

        for (auto& worker : workers) {
            if (worker.joinable()) worker.join();
        }
        metrics.hash_seconds += (MPI_Wtime() - hash_s);

        // Collect per-thread timing for Load Imbalance Factor (accumulate across steps)
        double step_max_thread = 0.0, step_sum_thread = 0.0;
        int step_active_threads = 0;
        for (int t = 0; t < config.threads_per_rank; ++t) {
            if (thread_times[t] > 0.0) {
                if (thread_times[t] > step_max_thread) step_max_thread = thread_times[t];
                step_sum_thread += thread_times[t];
                step_active_threads++;
            }
        }
        double step_avg_thread = step_active_threads > 0 ? step_sum_thread / step_active_threads : 0.0;
        if (step_max_thread > global_max_thread) global_max_thread = step_max_thread;
        global_avg_thread += step_avg_thread;

        // 4. Coarse-grained Gathering of Structural Meta-Data
        comm_s = MPI_Wtime();
        MPI_Gather(local_step_digests.data(), static_cast<int>(CHUNKS_PER_RANK_PER_STEP * SHA256_DIGEST_LENGTH), MPI_UNSIGNED_CHAR,
                   rank == 0 ? reinterpret_cast<unsigned char*>(master_gather_buffer.data()) : nullptr,
                   static_cast<int>(CHUNKS_PER_RANK_PER_STEP * SHA256_DIGEST_LENGTH), MPI_UNSIGNED_CHAR,
                   0, MPI_COMM_WORLD);
        metrics.comm_seconds += (MPI_Wtime() - comm_s);

        if (rank == 0) {
            std::size_t chunks_remaining = total_chunks - global_digests.size();
            std::size_t chunks_to_append = std::min(static_cast<std::size_t>(CHUNKS_PER_RANK_PER_STEP * world_size), chunks_remaining);
            for (std::size_t i = 0; i < chunks_to_append; ++i) {
                global_digests.push_back(master_gather_buffer[i]);
            }
        }
    }

    // 5. Distributed Hash Table: Partition global index across all ranks
    double dht_start = MPI_Wtime();

    // Each rank builds a list of digests it needs to send to each owner
    std::vector<std::vector<Digest>> send_buffers(world_size);
    std::vector<int> send_counts(world_size, 0);

    // Rank 0 distributes digests to DHT owners
    if (rank == 0) {
        for (const auto& d : global_digests) {
            int owner = dht_owner(d, world_size);
            send_buffers[owner].push_back(d);
            send_counts[owner]++;
        }
    }

    // Broadcast counts so each rank knows its partition size
    std::vector<int> recv_counts(world_size, 0);
    if (rank == 0) recv_counts = send_counts;
    MPI_Bcast(recv_counts.data(), world_size, MPI_INT, 0, MPI_COMM_WORLD);

    // Compute send displacements and flatten send buffers on rank 0 only
    std::vector<int> send_displs(world_size, 0);
    int send_total = 0;
    for (int i = 0; i < world_size; ++i) {
        send_displs[i] = send_total * SHA256_DIGEST_LENGTH;
        send_total += send_counts[i];
    }

    // Flatten send buffers (byte-level) — only rank 0 has data
    std::vector<unsigned char> flat_send(send_total * SHA256_DIGEST_LENGTH);
    if (rank == 0) {
        int buf_offset = 0;
        for (int i = 0; i < world_size; ++i) {
            for (const auto& d : send_buffers[i]) {
                std::memcpy(flat_send.data() + buf_offset, d.data(), SHA256_DIGEST_LENGTH);
                buf_offset += SHA256_DIGEST_LENGTH;
            }
        }
    }

    // Convert send counts to byte counts for MPI_UNSIGNED_CHAR
    std::vector<int> send_byte_counts(world_size);
    for (int i = 0; i < world_size; ++i) {
        send_byte_counts[i] = send_counts[i] * SHA256_DIGEST_LENGTH;
    }

    // Personal scatter: rank 0 sends each rank its partition
    std::vector<unsigned char> local_recv(recv_counts[rank] * SHA256_DIGEST_LENGTH);
    MPI_Scatterv(
        rank == 0 ? flat_send.data() : nullptr,
        send_byte_counts.data(), send_displs.data(), MPI_UNSIGNED_CHAR,
        local_recv.data(), recv_counts[rank] * SHA256_DIGEST_LENGTH, MPI_UNSIGNED_CHAR,
        0, MPI_COMM_WORLD
    );

    // Each rank builds its local partition hash set
    std::size_t local_unique = 0;
    int local_count = recv_counts[rank];
    if (local_count > 0) {
        std::unordered_set<Digest, DigestHash> local_set;
        local_set.reserve(local_count);
        for (int i = 0; i < local_count; ++i) {
            Digest d;
            std::memcpy(d.data(), local_recv.data() + i * SHA256_DIGEST_LENGTH, SHA256_DIGEST_LENGTH);
            local_set.insert(d);
        }
        local_unique = local_set.size();
    }

    // Reduce unique counts across all ranks
    std::size_t global_unique = 0;
    MPI_Reduce(&local_unique, &global_unique, 1, MPI_UNSIGNED_LONG_LONG, MPI_SUM, 0, MPI_COMM_WORLD);

    // Reduce per-rank max/avg thread times to Rank 0 for global LIF calculation
    double rank_max_thread = global_max_thread;
    double rank_avg_thread = global_avg_thread;
    MPI_Reduce(&rank_max_thread, &global_max_thread, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);
    MPI_Reduce(&rank_avg_thread, &global_avg_thread, 1, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD);
    if (rank == 0) global_avg_thread /= world_size;

    metrics.dht_seconds = MPI_Wtime() - dht_start;
    metrics.total_seconds = MPI_Wtime() - total_start;

    // 6. Final Report (Rank 0)
    if (rank == 0) {
        double dedup_ratio = global_unique == 0 ? 1.0 : static_cast<double>(total_chunks) / global_unique;
        double throughput_mbps = metrics.total_seconds > 0 ? (file_size / (1024.0 * 1024.0)) / metrics.total_seconds : 0.0;
        double load_imbalance = global_avg_thread > 0 ? (global_max_thread / global_avg_thread) - 1.0 : 0.0;

        std::cout << std::fixed << std::setprecision(6)
                  << "{"
                  << "\"total_chunks\":" << total_chunks << ","
                  << "\"unique_chunks\":" << global_unique << ","
                  << "\"duplicate_chunks\":" << (total_chunks - global_unique) << ","
                  << "\"dedup_ratio\":" << dedup_ratio << ","
                  << "\"chunk_size_bytes\":" << config.chunk_size << ","
                  << "\"mpi_ranks\":" << world_size << ","
                  << "\"threads_per_rank\":" << config.threads_per_rank << ","
                  << "\"read_seconds\":" << metrics.io_seconds << ","
                  << "\"hash_seconds\":" << metrics.hash_seconds << ","
                  << "\"dht_seconds\":" << metrics.dht_seconds << ","
                  << "\"comm_seconds\":" << metrics.comm_seconds << ","
                  << "\"total_seconds\":" << metrics.total_seconds << ","
                  << "\"throughput_mbps\":" << throughput_mbps << ","
                  << "\"load_imbalance_factor\":" << load_imbalance
                  << "}" << std::endl;
    }

    MPI_Finalize();
    return 0;
}
