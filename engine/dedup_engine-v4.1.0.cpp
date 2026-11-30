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
#include <thread>
#include <unordered_set>
#include <vector>

namespace {

constexpr std::size_t CHUNK_SIZE = 8 * 1024;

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

using DigestSet = std::unordered_set<Digest, DigestHash>;

struct RunResult {
    std::size_t total_chunks = 0;
    std::size_t unique_chunks = 0;
    double hash_seconds = 0.0;
};

void hash_partition(const std::string& path, std::size_t chunk_size,
                    int num_threads, RunResult& result,
                    std::vector<unsigned char>& serialized_digests) {
    std::ifstream file(path, std::ios::binary | std::ios::ate);
    if (!file.is_open()) {
        std::cerr << "ERROR: Cannot open " << path << std::endl;
        return;
    }
    std::size_t file_size = file.tellg();
    file.close();

    std::size_t total_chunks = (file_size + chunk_size - 1) / chunk_size;
    double start = MPI_Wtime();

    int nt = std::min<int>(num_threads, total_chunks);
    nt = std::max<int>(nt, 1);
    std::vector<std::thread> workers;
    std::vector<DigestSet> local_sets(nt);
    std::vector<std::size_t> local_counts(nt, 0);

    constexpr std::size_t BATCH = 128;

    auto fn = [&](int tid, std::size_t begin, std::size_t end) {
        std::ifstream local_file(path, std::ios::binary);
        std::vector<char> batch_buf(BATCH * chunk_size, 0);
        for (std::size_t b = begin; b < end; b += BATCH) {
            std::size_t bend = std::min(b + BATCH, end);
            std::size_t nbytes = (bend - b) * chunk_size;
            std::size_t offset = b * chunk_size;
            std::size_t to_read = std::min(nbytes, file_size - offset);
            local_file.seekg(offset);
            std::size_t gcount = local_file.read(batch_buf.data(), to_read).gcount();
            if (gcount < nbytes)
                std::fill(batch_buf.begin() + gcount, batch_buf.begin() + nbytes, 0);
            for (std::size_t i = b; i < bend; ++i) {
                auto* ptr = reinterpret_cast<unsigned char*>(
                    batch_buf.data() + (i - b) * chunk_size);
                Digest digest;
                SHA256(ptr, chunk_size, digest.data());
                local_sets[tid].insert(digest);
                local_counts[tid]++;
            }
        }
    };

    std::size_t cpt = total_chunks / nt;
    std::size_t rem = total_chunks % nt;
    std::size_t b = 0;
    for (int t = 0; t < nt; ++t) {
        std::size_t e = b + cpt + (t < static_cast<int>(rem) ? 1 : 0);
        workers.emplace_back(fn, t, b, e);
        b = e;
    }
    for (auto& w : workers) if (w.joinable()) w.join();

    DigestSet merged;
    for (auto& ls : local_sets)
        for (auto& d : ls) merged.insert(d);

    result.total_chunks = total_chunks;
    result.unique_chunks = merged.size();
    result.hash_seconds = MPI_Wtime() - start;

    serialized_digests.reserve(merged.size() * SHA256_DIGEST_LENGTH);
    for (auto& d : merged)
        serialized_digests.insert(serialized_digests.end(), d.begin(), d.end());
}

}

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);

    int rank, world_size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &world_size);

    if (argc < 4 || std::string(argv[1]) != "--data-parallel") {
        if (rank == 0)
            std::cerr << "Usage: " << argv[0]
                      << " --data-parallel <data_dir> <chunk_size> <threads>" << std::endl;
        MPI_Finalize();
        return 1;
    }

    std::string data_dir = argv[2];
    std::size_t chunk_size = std::max<std::size_t>(1024, std::strtoull(argv[3], nullptr, 10));
    int threads_per_rank = std::max<int>(1, std::atoi(argv[4]));

    double global_start = MPI_Wtime();

    std::string filepath = data_dir + "/partition_" + std::to_string(rank) + ".dat";
    RunResult result;
    std::vector<unsigned char> serialized_digests;
    hash_partition(filepath, chunk_size, threads_per_rank, result, serialized_digests);

    std::size_t global_chunks = 0;
    std::size_t global_unique_sum = 0;
    MPI_Reduce(&result.total_chunks, &global_chunks, 1,
               MPI_UNSIGNED_LONG_LONG, MPI_SUM, 0, MPI_COMM_WORLD);
    MPI_Reduce(&result.unique_chunks, &global_unique_sum, 1,
               MPI_UNSIGNED_LONG_LONG, MPI_SUM, 0, MPI_COMM_WORLD);

    int send_count = static_cast<int>(serialized_digests.size());
    std::vector<int> recv_counts(world_size);
    MPI_Gather(&send_count, 1, MPI_INT,
               recv_counts.data(), 1, MPI_INT, 0, MPI_COMM_WORLD);

    std::vector<unsigned char> all_digests;
    std::vector<int> displs(world_size, 0);
    if (rank == 0) {
        int total = 0;
        for (int i = 0; i < world_size; ++i) {
            displs[i] = total;
            total += recv_counts[i];
        }
        all_digests.resize(total);
    }

    MPI_Gatherv(serialized_digests.data(), send_count, MPI_UNSIGNED_CHAR,
                all_digests.data(), recv_counts.data(), displs.data(),
                MPI_UNSIGNED_CHAR, 0, MPI_COMM_WORLD);

    double global_end = MPI_Wtime();

    if (rank == 0) {
        DigestSet global_set;
        for (std::size_t i = 0; i < all_digests.size(); i += SHA256_DIGEST_LENGTH) {
            Digest d;
            std::memcpy(d.data(), all_digests.data() + i, SHA256_DIGEST_LENGTH);
            global_set.insert(d);
        }

        double total_sec = global_end - global_start;
        double comm_sec = total_sec - result.hash_seconds;
        double dedup_ratio = global_chunks == 0 ? 1.0
            : static_cast<double>(global_chunks) / global_set.size();
        double tp = total_sec > 0
            ? (global_chunks * chunk_size) / (1024.0 * 1024.0) / total_sec : 0.0;

        std::cout << std::fixed << std::setprecision(6)
                  << "{\"mode\":\"data_parallel\","
                  << "\"mpi_ranks\":" << world_size << ","
                  << "\"threads_per_rank\":" << threads_per_rank << ","
                  << "\"total_chunks\":" << global_chunks << ","
                  << "\"unique_chunks\":" << global_set.size() << ","
                  << "\"dedup_ratio\":" << dedup_ratio << ","
                  << "\"chunk_size_bytes\":" << chunk_size << ","
                  << "\"total_seconds\":" << total_sec << ","
                  << "\"hash_seconds\":" << result.hash_seconds << ","
                  << "\"comm_seconds\":" << comm_sec << ","
                  << "\"throughput_mbps\":" << tp
                  << "}" << std::endl;
    }

    MPI_Finalize();
    return 0;
}
