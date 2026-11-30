# Panel Comments

## Sir Lucman
- Architectural diagram not AI generated.
- SHA256 overhead citations, literature, put in chapter 2
- Definition of terms about the meaning of node, what is node, be specific.
- Recommendations, add a decentralized approach but with load balancing for fault tolerance. Also for centralized.
- Try to compare the existing systems, compare the performance only. 

## Ma'am Johaira
- Dataset is different from decentralized vs centralized(5GB for centralized vs decentralized 10GB) it should be fair cause it is comparing. The size should be same for both centralized and decentralized. To see the comparison of the two architecture.
- Is there any alternative for MPI_Scatterv for the centralized. If we can do any alternative for the centralized architecture to make it successful instead of using the MPI_Scatterv for centralized. To make it optimized for the centralized architecture.
- References, most of the references are not updated, and when publishing, as much as possible, it should be within the last 5 years for the references. We will be having a hard time to publish it, if the references is not recent.
- Find an updated literature for Data Deduplication, MPI, Pthreads, Hyrbrid Pthreads-MPI.
- How did I come up with the number of test cases. Make sure that the test cases matrix is shown. Add formula on how did I come up with the test cases if possible.
- Avoid using the phrase "statistically significant", but there is no statistical analysis. Avoid it, especially if there is no like ANOVA, or something. If only mean and average, do not use that kind of phrase. Use a phrase that is safe, like for example "measured or observed or etcetera"
- Make sure to put the descriptive statistics like mean, average, standard deviation or something.
- According to title, what kind of cloud storage is being used?
- For the simulation, make sure to use the MinIO, and make sure to put it in the manuscript. Cause MinIO is the one that will defend the term "in a Cloud Storage System"
- Make sure that MinIO will be mentioned properly, not in recommendation. Also add it in the diagrams for the data.
- Picture the setup so that it can be added to the appendices, for the setup.
- Did you try to compare the result of the experiment or the simulation to the existing or other deduplication frameworks?
- Make sure that you can compare and evaluate the performance of the proposed Hybrid Framework against baseline implementations.
- One node goes down, the process stops. So add it on scope and limitation.

# Adviser Comment
## Sir Jojo
- Do not compare unfair dataset
- For out of scopes, just add it in the recommendations.
- Hardware limitation and Setup Limitation, add it on Scope and Limitation.
- Network Limitation, same, put it in Scope and Limitations.
- Add it on the recommendation about the dynamic fault tolerance(like when one node goes down, during process, it will load balance to healthy nodes).

# Final Comments After Assertation
## Ma'am Johaira
- Experiment again with fair data using 5GB.
- Figures generated AI, replace it with your own.