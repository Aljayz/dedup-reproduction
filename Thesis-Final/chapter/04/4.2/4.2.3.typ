#set heading(depth: 3)

=== Software Environment <4.2.3>

#par(first-line-indent: 3em)[The software stack was identical on all four nodes. The same four machines served every run (server1, then server3, server4, and server14 as the node count rose), with no container or virtual machine between the binaries and the hardware, so a difference between ranks could only come from the code under test. Each run's metadata records the node set, the 8,192-byte chunk size and a SHA-256 of the dataset partition processed, which makes the paired comparison checkable rather than asserted.]

#list(indent: 3em)[*Operating system:* Ubuntu Server 22.04 LTS, 64-bit.]
#list(indent: 3em)[*MPI implementation:* Open MPI 4.1.5 with TCP over the wireless interface; no RDMA fabric exists, so the interface characterised in @4.2.2 is the only path between ranks @gropp2014.]
#list(indent: 3em)[*Threading library:* C++11 `std::thread` over POSIX Threads. GCC implements `std::thread` on `libpthread` and the sources link with `-pthread`, so the workers are pthreads at the ABI; the centralized engine also calls `pthread_setaffinity_np` directly to pin each worker to a core. Thread creation, the join and the merge point stay explicit in the source, with no directive runtime between them @butenhof1997.]
#list(indent: 3em)[*Compiler:* GNU GCC 11.4.0 with `-O3` and no architecture-specific flags, so one binary runs on every node and both engines pass the same optimiser @zhai2023.]
#list(indent: 3em)[*Cryptographic library:* OpenSSL 3.0, with SHA-256 from the `EVP_Digest` interface, not a hand-written implementation.]
#list(indent: 3em)[*Build and version control:* GNU Make and Git, with the same commit on every node throughout.]
#list(indent: 3em)[*Measurement:* wall-clock timing in the harness and `MPI_Wtime` intervals around collectives. In all 2,460 runs the wall-clock total equals or exceeds the sum of the hashing and communication intervals to within rounding; the remainder is chunking and local I/O. Logs were reduced off-line, so no measurement includes analysis cost.]

#par(first-line-indent: 3em)[Fixing the compiler version and disabling architecture-specific optimisation is deliberate. Both engines are compiled from the same source tree with the same flags, so a compiler that vectorised one hashing loop differently from the other would introduce a difference the design cannot attribute @zhai2023. The stack also fixes what the study does not vary: chunk size, digest algorithm, digest width and one merge point per rank (@4.2.4). @6.6 then changes a single property, whether raw data or digests cross the network, and where work is scheduled (@4.1.2).]
