---
document_id: ChromaDB_IBM
source_file:
source_type: IBM_course
source_url: https://apps.emeritus.skillsnetwork.site/learning/course/course-v1:IBMSkillsNetwork+AI0222EN+v1/block-v1:IBMSkillsNetwork+AI0222EN+v1+type@sequential+block@c0e2f5b600834806a153714db477a309/block-v1:IBMSkillsNetwork+AI0222EN+v1+type@vertical+block@f7fbd6a0337a4b0e94fa816d37bbee15
session_type:
course: "IBMSkillsNetwork AI0222EN RAG: Vector Databases with ChromaDB"
session_date: 2026-09-30
language: en
technical_depth: low_to_medium
rag_ready: false
chunking_strategy: topic_based_with_timestamp_provenance
speaker_names_preserved: false
transcript_cleaned: false
source: notes
additional_reading:
impl_example1: "[[chromadb_sample.ipynb]]"
imple_example2:
topics: RAG, ChromaDB, similarity search, vectors
retrieved_at:
---
## ## Vector Database Concepts
Welcome to this video, where you will explore essential vector database concepts. Traditional databases have been the standard for data management. With the availability of increasingly complex data types, the need for a more advanced solution has led to the development of vector databases. After watching this video, you will be able to discuss the importance of vector databases, describe vector database characteristics, and explain vectors and their elements.
Companies use vector databases as libraries to find information, mine data, and teach
computers how to learn.
**Vector databases simplify data storage, organization, and retrieval by organizing data points in**
**a multidimensional space based on their proximity.** You can retrieve vector data representations from their databases to perform analytical tasks such as **grouping items, classifying items, and suggesting relationships among** **items.** 
Let's take a closer look at these uses. Vector databases handle complex data types and the analysis of nontraditional data, including relationship data such as social likes, geospatial data, and genomic data, which are difficult for traditional systems to store and manage. When using traditional databases, these data types often need a lot of preprocessing and transformation.
**Vector databases are great at handling complex data types for easy storage, fast retrieval,**
**and complex data analysis.** Vector databases can quickly and accurately locate related items, **known as a similarity** **search**, based on each database item's proximity to each other in the high-dimensional space where the vectors represent data. Similarity searches are essential for finding images and sounds, receiving and providing suggestions or recommendations, and genetic analysis. Vector databases use **techniques including distributed computing, indexing, and parallel**
**processing** to quickly manage big data sets and process queries. Whether your domain is biology, healthcare, e-commerce, social media, or traffic planning, your industry depends on the ability to store and analyze enormous amounts of data quickly. Vector databases can help with climate analysis, calculating patient outcomes, delivering product recommendations, sharing social connection suggestions, and conducting traffic analysis. 
Vector databases are an integral component of machine learning and artificial intelligence AI systems. They are a natural way to store and explore machine learning data. Vector databases easily integrate into machine learning pipelines and speed up the creation and release of AI-powered apps. All relational databases store information in the form of tables. **At its core, a vector database stores data as high-dimensional vector data, also referred** **to as vectors.** 
Vectors are mathematical objects that are defined by their size and direction. Vectors can represent many kinds of data, including images, sounds, text files, pattern data, map data, genomic information, and others. **A vector in a vector database is a mathematical way to show data points in a place with more** **than one dimension.** A vector, an array of numerical values that relate to different features or attributes of the data, is used to show each data point. Each numerical point is a dimension.
For example, suppose you are looking for books on an online platform. The platform contains multiple books or novels based on fiction, nonfiction, and science fiction. Now, see how you can represent these books in terms of vectors. For example, a fiction book uses vector numbers of 1, 350, 2003, and 4.5. A nonfiction book uses vector numbers such as 2, 250, 2015, and 4.8. And a science fiction book uses vector numbers of 3, 400, 1990, and 4.2. Here, the first number  represents the genre. For example, the number 1 is for fiction, the number 2 is for nonfiction, and the number 3 is for science fiction. The second number represents the number of pages in the book. The third number represents the book's publication year. And the fourth number represents the book's average rating. Next, let's say you are interested in science fiction books with approximately 200 pages and ratings between 4.7 and 5.0. Next, review the list of science fiction books available online. Book 1 contains vector values of 1, 180, 2010, 4.6. Book 2 contains vector values of 1, 220, 2005, 4.8. Book 3 contains vector values of 1, 210, 2015, 4.9. Book 4 contains vector values of 1, 190, 2018, 4.7. And Book 5 contains vector values of 1, 200, 2012, 4.5. Rather than searching the entire platform, these vector points provide a better experience and help you locate science fiction books with approximately 200 pages with a rating between 4.7 and 5.0. 
In this video, you learned that **vector databases simplify data storage, organization, and retrieval**
**of complex data types, including images, likes, sounds, text files, pattern data, map data,**
**genomic information, and others.** You can use vector databases for analysis tasks that group items, classify items, and suggest relationships among items. Vector databases, an integral part of machine learning and for data in diverse domains, offer high performance and scalability.
Vector databases store data as mathematical objects defined by size and direction. Vector databases use distributed computing, indexing, and parallel processing techniques
to quickly manage big data sets and process queries. A vector is an array of numerical values relating to different features or data attributes. 
## Vector Databases Versus Traditional Databases
### Vector databases
A vector database is a specialized database designed to store and query vectorized data rapidly. Unlike conventional databases, which organize data in tables, a vector database represents data as vectors in a multi-dimensional space. These vectors encapsulate essential attributes of the items they represent, making vector databases ideal for tasks requiring similarity searches, nearest neighbor queries, and assessing distances or similarities between vectors.
### Vector databases data storage
Vector databases store data formatted so that numerical vectors depict each data item. These numbers signify various attributes or features of the object, with each vector dimension corresponding to a specific attribute. For instance, in an image database, each image may be represented as a vector of pixel values, while a text database might represent each piece of text as a vector of word frequencies. In the following illustration you can see that you can take images, text (including text strings), and audio, then apply the appropriate transformer to create vector embeddings, and then store the data in vector databases for further use.

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/_sma9Q7csaH8Wr1F_nSftg/200754-008-Vector-DB-reading-image1.png)

### Vector libraries
Vector libraries within in-memory vector databases. Besides libraries, Vector databases use pre-configured algorithms to store and update data. You'll find commercially available vector libraries for similarity. In contrast, vector databases have full CRUD (create, read, update, and delete) capabilities. Additionally, vector databases are often a part of enterprise-level production deployments.
## Relational database organization
A relational database organizes data into tables, utilizing rows and columns. Relational databases use structured query language (SQL) for data querying and manipulation, adhering to the relational model. Relational databases excel in managing structured data where relationships between different entities are well-defined.
## Relational database data storage
Relational databases store data in tables, each representing a distinct entity or relationship. Each row in a table corresponds to a record, while each column represents a property or attribute. Tables contain data and get connected, having relationships. With other tables using keys, such as main and foreign keys. In a relational database, users can perform transactions, queries, and internal processes on stored data or objects (database files) within rows and columns of tables.

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/PrkzwPQoWDr1WbpY8DSV6A.png)
The database structures data in these tables and establishes connections between the tables using keys identified as primary and foreign keys. A relational database query manipulates the rows and columns using SELECT, INSERT, UPDATE, and DELETE operations.
## Vector and relational databases compared

Check out this comparative table to understand the distinctions between vector and relational databases, which is crucial for selecting the appropriate database type for specific needs.

| **Function**                  | **Traditional databases**                                                                                                | **Vector databases**                                                                                                                                                       |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Data Representation**       | Traditional databases organize data in a structured format using tables, rows, and columns, ideal for relational data.   | Vector databases represent data as multi-dimensional vectors, efficiently encoding complex and unstructured data like images, text, and sensor data.                       |
| **Data Search and Retrieval** | SQL queries are suited for traditional databases with structured data.                                                   | Vector databases specialize in similarity searches and retrieving vectorized data, facilitating tasks like image retrieval, recommendation systems, and anomaly detection. |
| **Indexing**                  | Traditional databases employ indexing methods like B-trees for efficient data retrieval.                                 | Vector databases use indexing structures like metric trees and hashing suited for high-dimensional spaces, enhancing nearest-neighbor searches and similarity assessments. |
| **Scalability**               | Scaling traditional databases can be challenging, often requiring resource augmentation or data sharding.                | Vector databases are designed for scalability, especially in handling large datasets and similarity searches, using distributed architectures for horizontal scaling.      |
| **Applications**              | Traditional databases are pivotal in business applications and transactional systems where structured data is processed. | Vector databases shine in analyzing vast datasets, supporting fields like scientific research, natural language processing, and multimedia analysis.                       |
## Vector Database Types
Welcome to a video about types of vector databases. After watching this video, you will be able to categorize popular vector databases based on their types, capabilities, and vendors, contrast the functions and characteristics of dedicated vector databases with databases that support vector search, and identify popular vendors of dedicated vector databases and databases that support vector search.
### **In-memory vector databases**
As the name suggests, **in-memory vector databases** store vectors directly in memory. This approach enables swift read and write operations, making these databases ideal for applications that require rapid access to data, including real-time analytics and recommendation systems. **In-memory database vector databases include RedisAI and TorchServe.** For example, RedisAI is an in-memory vector database that supports storing and querying vectors for tasks like similarity search, classification, and clustering.
### **Disk-based vector databases
Next, **disk-based vector databases store vectors on a disk**. This method suits large datasets that exceed memory capacity. These databases employ sophisticated indexing and compression techniques to enhance storage and retrieval efficiency.
Disk-based vector databases include Annoy, Milvus, and Scan. As an example, **Annoy, which stands for Approximate Nearest Neighbors Oh Yeah**, is one database in this category. Annoy stores vectors on disk and constructs indexes for quick retrieval applications. Annoy reports that it's built for fast approximate nearest neighbor searches and is ready for recommendation systems and information retrieval applications. 
### **Distributed vector databases**
**Distributed vector databases** spread vector data across multiple nodes or servers. Distributed vector databases provide horizontal scalability and fault tolerance, making these databases suitable for managing massive datasets and high-throughput tasks. Related database vendors include **FAISS, Elasticsearch with Vector Plugin, and DaskML**. One notable example is Facebook AI Similarity Search, or FAISS, which is a distributed and optimized database designed for similarity searches in high-dimensional spaces and partitioning data across nodes to achieve scalable and speedy searches.
### Graph-based vector databases**
**Graph-based vector databases** model data as graphs, with nodes and edges representing vector attributes or embeddings. These databases excel in capturing complex relationships and facilitating graph analytics. Graph-based vector database vendors include **Neo4j, Amazon Neptune, and TigerGraph**. For example, Neo4j is a graph-based database that supports storing vectors as node properties or attributes.Neo4j allows queries and vector data analysis within the context of a graph. Neo4j capabilities support social network analysis, recommendation systems, and knowledge graphs. 
### **Time series vector databases**
Next, let's learn about **time series vector databases**. Time series vector databases manage data collected over time intervals and represent this data as vectors. These databases serve as robust tools for analyzing temporal patterns and anomalies. Some notable databases in this category include **InfluxDB, TimescaleDB, and Prometheus**. InfluxDB, a vendor in this space, allows vector storage alongside time-stamped data. This capability enables querying and analyzing time series vectors to detect patterns, forecast trends, and monitor system metrics in IoT, monitoring, and anomaly detection applications. 
### Dedicated vector databases Vs. databases that support vector search
Next, let's contrast dedicated vector databases with databases that support vector search. They are different from each other. Let's learn more. As the name suggests, **dedicated vector databases** are systems that use their own special characteristics and optimizations to store, index, query, and analyze large amounts of vector data quickly and accurately. Similarity search, clustering, and classification work more efficiently using vector databases. 
### **Characteristics of dedicated vector databases**
Next, discover the essential **characteristics of dedicated vector databases**. First, to store and retrieve vectors quickly, dedicated vector databases often use unique data structures like **reversed indexes, product quantization, and locality-sensitive hashings**, **or LSH**. These databases support **vector operations like nearest neighbor search, similarity search, and distance calculations,** which lets users do complex searches on vector data. Dedicated vector databases are made to be scalable so that users can store and query big vector data sets quickly across clusters or distributed systems. These databases put speed first, using optimized algorithms and data structures to get quick answers to queries, even for vector data with a lot of dimensions. And users can change the parameters for indexing and searching to get the best results for certain use cases or types of data. Some currently **popular dedicated vector databases include FAISS (Facebook AI Similarity Search), Annoy (Approximate Nearest Neighbors Oh Yeah!), and Milvu**s.
Next, in contrast, let's examine how other database technologies support vector search. **Databases that support vector search** are either regular database systems or data processing frameworks that let you store and query vector data. Even though these databases may not be made for vector operations, they have tools or add-ons that let users perform vector searches along with other types of queries. **So, what characteristics are important for these databases?** These databases let users **store vector data as part of their data model. This data can be stored as blobs, arrays, or user-defined types or UDTs.** Some databases let you **organize vector data using standard or custom index structures**. This makes it easy to get vectors based on metrics like similarity or distance. Many databases have add-ons or integrations that let users take action on vector data using special libraries or plug-ins. For example, when performing similarity searches or other vector-related tasks, users can use external tools. Though these databases allow vector search, they might not be as fast or as well optimized as dedicated vector databases. Users must consider functionality, performance, and scalability relevant to their needs. 
### Database vendors that support vector search
Here are some **database vendors that support vector search**.
First, **Single Store with Vector Database Processing** works with IBM Watson X.AI. Next, **ElastiSearch** has its vector add-on. **PostgreSQL includes its PostGIS add-on** for vectors in space. **MySQL** has its own indexes for vector search. ** ** performs vector functions in memory. And **Apache MongoDB and Apache Cassandra support vector searching** with flexible schemas. 
In this video, you learned that vector-based database types include in-memory, disk-based,
distributed, graph-based, and time-based databases. Time-based databases speed performance for recommendation systems, social network analysis, knowledge graphs, graph analysis, and other complex tasks. Dedicated vector databases use data structures, reversed indexes, product quantization, and locality-sensitive hashing, LSH, that provide scalability, deliver speed, and enhance customization. Regular database vector database vendors include FICE, Annoy, and Milvus. Databases that support vector search are either regular database systems or data processing frameworks that let you store data as blobs, arrays, or user-defined types.
And notable vendors that support vector search include Single Store with its support for
IBM Watson X.AI, Elasticsearch, PostgreSQL, MySQL, RedisAI, Apache MongoDB, and Apache Cassandra.
## Applications of Vector Databases
Welcome to this video, where you can explore how companies and individuals use vector databases. After watching this video, you will be able to 
- Describe how you can use vector databases to analyze images and video. 
- Explain how vector databases enable recommendations.
- Describe vector databases that support geospatial analysis and location-based services
- Summarize how vector databases deliver social and marketing insights.
You can use vector databases to 
- perform feature extraction and representation
	- Vector databases store high-dimensional feature vectors to perform feature extraction and representation.
	-  You can then view aspects of images, such as color histograms, texture descriptions, or deep learning embeddings.
- similarity searches
	- Similarity searches use a vector database's ability to store feature vectors.
	- You can employ these capabilities to locate images, summarize videos, and suggest images and videos based on content
- process real-time data.
	- Real-time access vector databases provide horizontal scalability for real-time data storage.
	- You can use these capabilities to perform video surveillance, object recognition, and live-event analysis.
For example, a photo-sharing app stores embeddings or small versions of user photos in a vector
library. When you add a new image, the app looks at the embedding to see if it matches the other
photos in the database. If the photo resembles other photos, the recommendation system suggests other similar photos that can be used to tag or organize albums.
### Recommendation systems
- Embedded storage and **nearest neighbor search** incorporate numerical representations of items or entities, known as embeddings, generated by the recommendation system. You can access the vector data's likes and traits to provide improved, personalized suggestions.
- To deliver performance improvement and scalability, vector databases provide scalability to handle additional searches and vectors that improve query processing and indexing.
- These capabilities power fast, scalable recommendation services for large numbers of concurrent users.
- Vector databases provide cross-domain suggestions using embeddings, enhancing recommendation systems' completeness.
- For example, a streaming service keeps movie embeddings in a vector library. After you watch a movie, the system uses embeddings of related movies from the database to recommend other movies you might like.
### Geospatial analysis and location-based services
- To store and index data efficiently, vector databases use indexing methods, like Rtree or Quadtree, to store geospatial data like addresses, polygons, GPF locations, and more.
- These capabilities provide answers for spatial queries, like closeness searches, range queries, and spatial joins, for GPS information and other mapping needs.
- Another task is the provision of location-based suggestions. Vector databases combine geospatial data with user preferences and location information to suggest nearby events, services, and places of interest.
- Vector databases specialize in delivering real-time geospatial analytics. Vector databases can process real-time streaming data, group items together spatially, and recognize spatial patterns.
- These capabilities power apps like vehicle trafficking, fleet management, dynamic vehicle routing, and even locating hotspots.
- Imagine you are on vacation and using a navigation app to locate a restaurant. 
	- The navigation app uses a vector database to store the GPS locations of places to eat and visit.
	- The app checks the database and provides a list of restaurants within a certain distance of your location.
### Marketing and Social media insights
- Vector databases provide distributed storage and parallel processing for horizontal scalability by distributing data and queries across multiple nodes or groups.
- This capability enables marketing and social sites to process big data and handle simultaneous queries for SEO calculations and user profile management.
- To reduce latency and boost overall speed, vector databases also use optimized caching and query execution plans.
- These capabilities speed the delivery of trending analytics to influencers and advertisers. Vector databases support auto-scaling and dynamic resource allocation to adjust to the ever-changing number of tasks.
- This capability enables your company to scale hardware and cloud resource usage for the best performance and lower costs. 
- An example of a vector database used for marketing and social media is a site that maintains user profiles and keeps track of their hobbies, such as cycling, running, and swimming.
- As the number of users grow, the platform adds more hardware for the databases to handle the extra work of maintaining user profiles and tracking user interests, including clicks on products they like, without slowing down response times.
In this video, you learned that organizations can make data-driven apps that work well and
can be expanded to many areas using their strengths. You can use vector databases for image and video analysis, including feature aspects, similarity searches, and real-time data processing. Vector databases use embeddings and cross-domain suggestions to enhance the completeness of recommendation systems. GPS, fleet management, and real-time traffic routing suggestions are built on vector database geospatial processing capabilities. And, vector databases enable marketing and social sites to scale resources to manage user profiles, deliver trend analysis, and optimize their cloud and other hardware use.
## What is Similarity Search?

**Similarity search** is the process of finding items in a dataset that are most similar to a given query item. It's widely used in:
- **Recommendation systems** (for example, suggesting similar movies)
- **Image and video retrieval**
- **Natural language processing** (for example, finding similar documents or sentences)
- **Biometrics** (for example, face recognition)
At the core of similarity search is a **distance or similarity metric** that quantifies how alike two data points are. The choice of metric depends on the nature of the data and the application.
### Some background Math

In this section, we'll go over some basic math concepts that will help explain how different distance metrics work. Don't worry if the details feel a bit complex, we won't be testing you on the math. These explanations are just here to give you a better sense of how and why the metrics differ from one another.
### What is the cosine of an angle?
Recall that the cosine of an angle is defined as the ratio of the length of the adjacent side to the length of the hypotenuse:  
```
cos(α) = adjacent / hypotenuse​
```
Diagramatically, this can be represented as follows:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/P2yg9CpNVeRGFZrkJJa7rQ/Screenshot%202025-05-23%20at%201-38-25%E2%80%AFPM.png)  
where the length of the adjacent side is```∣∣c∣∣```and the length of they hypotenuse is ```∣∣a∣∣```. Why we chose```∣∣c∣∣ and ∣∣a∣∣```to represent the lengths of the sides of this right-angle triangle will be apparent later on. For the above triangle, the cosine of angleααis given by the following formula: ```
cos(α) = ∣∣c∣∣ / ∣∣a∣∣​```.
Of course, it is possible to rearrange the above formula to solve for the length of the adjacent side```∣∣c∣∣```in order to express it in terms of the length of the hypotenuse```∣∣a∣∣```and the cosine of the angle **α**: 
```∣∣c∣∣=∣∣a∣∣cos(α)```. Replacing```∣∣c∣∣```with```∣∣a∣∣cos(α)``` results in the following diagram:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/5M77OhLIdXxGMYH5RbNCbQ/Screenshot%202025-05-23%20at%201-38-32%E2%80%AFPM.png)

### What is a vector?

A vector is a geometric object that has a length and a direction. It can be represented on a **Cartesian plane that has the same number of dimensions as the number of components in the vector**. For instance a vector with two components can be represented by a line from the origin on a 2-dimensional Cartesian plane, and a vector with three components can be represented by a line from the origin on a 3-dimensional Cartesian plane.
Consider the vectora=[4,8]a=[4,8]. This vector has two components, and can thus be represented on the 2 dimensional Cartesian plane using the following diagram:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/k3daDz7AEaGrdW4WAz-yAQ/Screenshot%202025-05-23%20at%202-20-44%E2%80%AFPM.png)

It is important to remember that ```a```is a _vector_ not a _length_ or magnitude. For clarity, the following diagram clearly indicates the vector components:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/Au9-S8zNUtcDcKHtoRfHgg/Screenshot%202025-05-23%20at%203-03-49%E2%80%AFPM.png)  
  

The magnitude of vector ```a```can be calculated using the L2 norm, which is also known as the Euclidean norm:```∣∣a∣∣=∑k=1nak2∣∣a∣∣=∑k=1n​ak2​```​, whereakak​ represents the k'th component of vectoraa, andnnrepresents the total number of components. For a vector with just two components,xxandyy, the magnitude of vector is given by the Pythagorean theorem:∣∣a∣∣=x2+y2∣∣a∣∣=x2+y2​. For instance, for the vectora=[4,8]a=[4,8]the magnitude is∣∣a∣∣=42+82≈8.94∣∣a∣∣=42+82​≈8.94:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/Nt-qZvink5-7N2Y5AeLooA/Screenshot%202025-05-23%20at%203-26-13%E2%80%AFPM.png)  
  

When vectors are used as embeddings, the direction of the vector typically encodes the semantic meaning or topic, while the magnitude (or length) of the vector can sometimes reflect the intensity, confidence, or salience of that meaning—such as how popular a product is or how authoritative a source might be.

### Multiple vectors

Multiple vectors can be plotted on the same Cartesian plane. The following diagram shows two vectors on a 2-dimensional plane: vectora=[4,8]a=[4,8]and vectorb=[11.5,5]b=[11.5,5]:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/qylHMInquwU-3NCCfA_QcA/Screenshot%202025-05-23%20at%201-31-08%E2%80%AFPM.png)  
  

The objective of a distance function is to provide a number that indicates how far apart these vectors are, with greater magnitudes indicating that the vectors are farther apart. In contrast, the objective of a similarity function is to provide a number that reflects how similar these vectors are, with greater numbers indicating that the vectors are more similar. In many instances, a similarity metric can be converted to a distance metric (and vice versa) using a very simple formula. Let's analyze some of the more common distance and similarity metrics.

### 📏 Common Distance and Similarity Metrics

#### 1. **L2 Distance (Euclidean Distance)**

**Definition**:  
The L2 distance between two vectorsaaandbbis the square root of the sum of the squared differences between corresponding elements:  
  
L2(a,b)= ∑i=1n(ai−bi)2L2(a,b)= ∑i=1n​(ai​−bi​)2​

**Example 1**:  
Let's see how we can calculate the L2 distance between vectorsa=[4,8]a=[4,8]and vectorb=[11.5,5]b=[11.5,5]:  
  
L2(a,b)= ∑i=1n(ai−bi)2L2(a,b)= ∑i=1n​(ai​−bi​)2​  
L2(a,b)= (a1−b1)2+(a2−b2)2L2(a,b)= (a1​−b1​)2+(a2​−b2​)2​  
L2(a,b)= (4−11.5)2+(8−5)2L2(a,b)= (4−11.5)2+(8−5)2​  
L2(a,b)≈8.08L2(a,b)≈8.08

**Example 2**:  
For higher dimensions we proceed analogously. For instance, to calculate the L2 distance between vectorsq=[1,2,3]q=[1,2,3]andr=[4,5,6]r=[4,5,6]:  
  
L2(q,r)= ∑i=1n(qi−ri)2L2(q,r)= ∑i=1n​(qi​−ri​)2​  
L2(q,r)= (q1−r1)2+(q2−r2)2+(q3−r3)2L2(q,r)= (q1​−r1​)2+(q2​−r2​)2+(q3​−r3​)2​  
L2(q,r)= (1−4)2+(2−5)2+(3−6)2L2(q,r)= (1−4)2+(2−5)2+(3−6)2​  
L2(q,r)= ≈5.20L2(q,r)= ≈5.20

**Diagram**:  
Diagramatically, the L2 distance can be represented as the straight-line distance between the tips of the arrows representing vectors in the Cartesian plane:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/OoUVTamIXV0S0GcuM3CVrg/Screenshot%202025-05-26%20at%203-49-12%E2%80%AFPM.png)  
  

##### **Properties**:

- The L2 distance measures the straight-line distance between two points in Euclidean space, following the principles of the Pythagorean theorem.
- It is sensitive to both the magnitude and direction of the vectors, meaning that changes in either can significantly affect the calculated distance.
- This distance metric is commonly used in applications involving spatial or geometric data, such as image analysis, computer vision, and geographic mapping.

##### **Use Case**:

- A common use case for L2 distance is determining the closest point to a given location in two-dimensional (2D) or three-dimensional (3D) space. This approach is frequently used in computer vision tasks, where spatial proximity between features or objects plays a critical role.

---

#### 2. **Dot Product (Inner Product) Similarity and Distance**

**Definition**:  
The dot product of two vectors is:  
  
a⋅b=∑i=1naibia⋅b=∑i=1n​ai​bi​

**Example 1**:  
Let's see how we can calculate the dot product between vectorsa=[4,8]a=[4,8]and vectorb=[11.5,5]b=[11.5,5]:  
  
a⋅b=∑i=1naibia⋅b=∑i=1n​ai​bi​  
a⋅b= a1b1+a2b2a⋅b= a1​b1​+a2​b2​  
a⋅b= 4×11.5+8×5a⋅b= 4×11.5+8×5  
a⋅b=86a⋅b=86

**Example 2**:  
For higher dimensions we proceed analogously. For instance, to calculate the dot product between vectorsq=[1,2,3]q=[1,2,3]andr=[4,5,6]r=[4,5,6]:  
  
q⋅r=∑i=1nqiriq⋅r=∑i=1n​qi​ri​  
q⋅r= q1r1+q2r2+q3r3q⋅r= q1​r1​+q2​r2​+q3​r3​  
q⋅r= 1×4+2×5+3×6q⋅r= 1×4+2×5+3×6  
q⋅r= 32q⋅r= 32

_**Note**_: Dot product is a similarity metric: the greater the dot product, the more similar the vectors are. In order to convert dot product to a distance, one calculates the negative of the dot product: the greater the negative dot product, the greater the distance between two vectors.

**Alternative Calculation**:  
We want to compute the dot product using only the magnitudes of the vectors. Ideally, this would involve simply multiplying the magnitudes together. However, since the vectors may point in different directions, we must account for the angle between them. To do this, we can project one vector onto the direction of the other before performing the multiplication. Consider the following diagram that projects the vectora=[4,8]a=[4,8]onto vectorb=[11.5,5]b=[11.5,5]:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/dgAPIJbEuzjFyl8GiND-EQ/Screenshot%202025-05-23%20at%201-30-22%E2%80%AFPM.png)  
  

On the above image vectoraa's projection onto vectorbbresults in a vector pointing in the same direction asbb represented by the orange chord that overlays part of vectorbb. Let's define the length of this projection vector as∣∣c∣∣∣∣c∣∣:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/e6c8ODQW0sPz95E00mTPHg/Screenshot%202025-05-23%20at%201-30-07%E2%80%AFPM.png)  
  

It turns out that we can calculate the dot producta⋅ba⋅b by multiplying the length of vectorbb(∣∣b∣∣∣∣b∣∣) by the length of the projection ofaa ontobb(∣∣c∣∣∣∣c∣∣):  
  
a⋅b=∣∣b∣∣ ∣∣c∣∣a⋅b=∣∣b∣∣ ∣∣c∣∣

Now, letαα represent the angle between vectorsaaandbb as shown in the above diagram. Note that the projection ofaa ontobb forms a right-angle triangle with length ∣∣c∣∣∣∣c∣∣ forming an adjacent side for angleααand the length∣∣a∣∣∣∣a∣∣forming the hypotenuse. This allows us to use the following equation for the cosine of an angle:  
  
cos(α)=adjacenthypotenusecos(α)=hypotenuseadjacent​  
  
cos(α)=∣∣c∣∣∣∣a∣∣cos(α)=∣∣a∣∣∣∣c∣∣​

Rearranging the above, we can solve for∣∣c∣∣∣∣c∣∣:  
  
∣∣c∣∣=∣∣a∣∣cos(α)∣∣c∣∣=∣∣a∣∣cos(α)

Finally, replacing∣∣c∣∣∣∣c∣∣with the∣∣a∣∣cos(α)∣∣a∣∣cos(α) in the calculation of the dot product:  
  
a⋅b=∣∣b∣∣ ∣∣c∣∣a⋅b=∣∣b∣∣ ∣∣c∣∣  
  
a⋅b=∣∣b∣∣ ∣∣a∣∣cos(α)a⋅b=∣∣b∣∣ ∣∣a∣∣cos(α)  
  
a⋅b=∣∣a∣∣ ∣∣b∣∣cos(α)a⋅b=∣∣a∣∣ ∣∣b∣∣cos(α)  

In other words, the dot producta⋅ba⋅bcan be calculated by multiplying the length ofaaby the length ofbb and the cosine of angleααbetweenaaandbb. Intuitively, the dot product is the multiplication of the lengths of two vectors after one of the vectors has been projected onto the other using the cosine of the angle in order to account for the fact that the vectors point in different directions. This concept can be partially portrayed using the following diagram:

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/8FsuIcqlyyZujKm7FURTzQ/Screenshot%202025-05-23%20at%201-29-48%E2%80%AFPM.png)  
  

In the above image, the length of the projection ofaaontobbis depicted as∣∣a∣∣cos(α)∣∣a∣∣cos(α), and the length of vectorbb is indicated as∣∣b∣∣∣∣b∣∣.The dot producta⋅ba⋅bis just the product of the lengths∣∣b∣∣∣∣b∣∣and∣∣a∣∣cos(α)∣∣a∣∣cos(α), or, when rearranged,∣∣a∣∣ ∣∣b∣∣cos(α)∣∣a∣∣ ∣∣b∣∣cos(α).

**Example of alternative calculation**:  
Let's see how we can calculate the dot product between vectorsa=[4,8]a=[4,8], vectorb=[11.5,5]b=[11.5,5], and angleα=39.94∘α=39.94∘:  
  
∣∣a∣∣=∑k=1nak2∣∣a∣∣=∑k=1n​ak2​​  
∣∣a∣∣=42+82∣∣a∣∣=42+82​  
∣∣a∣∣≈8.94∣∣a∣∣≈8.94  
∣∣b∣∣=∑k=1nbk2∣∣b∣∣=∑k=1n​bk2​​  
∣∣b∣∣=11.52+52∣∣b∣∣=11.52+52​  
∣∣b∣∣≈12.54∣∣b∣∣≈12.54  
cos(39.94)≈0.767cos(39.94)≈0.767  
a⋅b=∣∣a∣∣ ∣∣b∣∣cos(α)a⋅b=∣∣a∣∣ ∣∣b∣∣cos(α)  
a⋅b≈8.94×12.54×0.767a⋅b≈8.94×12.54×0.767  
a⋅b≈85.99a⋅b≈85.99

Which, after accounting for rounding errors, is equivalent to the length 86 we calculated before using the formulaa⋅b=∑i=1naibia⋅b=∑i=1n​ai​bi​.

### ##**Properties**:

- The dot product of two vectors can be positive, negative, or zero, depending on the angle between them.
- Larger dot product values typically indicate a higher degree of similarity between the vectors, especially when they are pointing in similar directions.
    - If a **distance-like metric** is needed, the **negative of the dot product** can be used. In this case, larger (more negative) values correspond to greater dissimilarity or distance.
- The dot product is sensitive to both the magnitude and direction of the vectors, meaning that changes in either will affect the result.
- It is frequently used in machine learning models, such as in neural networks for computing activations or in matrix factorization for recommendation systems.

**Use Case**: When the length of the vector (representing something such as relevance, confidence, or quantity) is meaningful. For instance, in recommendation systems, the direction of vectors typically indicates two products are about the same topic, but larger magnitudes might indicate that a product is more popular. In this case using dot product similarity makes sense, because one would want to recommend the products that are not only about the same topic, but also popular.

---

#### 3. **Cosine Similarity and Distance**

**Definition**:  
Cosine similarity measures the cosine of the angle between two vectors:  
  
cosine_similarity(a,b)=a⋅b∣∣a∣∣ ∣∣b∣∣cosine_similarity(a,b)=∣∣a∣∣ ∣∣b∣∣a⋅b​

_**Note**_: Cosine similarity is a similarity metric: the greater the cosine similarity, the more similar the vectors are. In order to convert cosine similarity to cosine distance, use one minus cosine similarity:  
cosine_distance(a,b)=1−cosine_similarity(a,b)cosine_distance(a,b)=1−cosine_similarity(a,b). The greater the cosine distance, the less similar the vectors are.

**Alternative Calculation**:  
Cosine similarity can be calculated even more efficiently if the vectors are normalized. In order to normalize a vector, divide it by its L2 norm:  
  
norm(a)=a∣∣a∣∣norm(a)=∣∣a∣∣a​

For instance, for the vectora=[4,8]a=[4,8]the normalized vector can be calculated as follows:  
  
∣∣a∣∣=∑k=1nak2∣∣a∣∣=∑k=1n​ak2​​  
∣∣a∣∣=42+82∣∣a∣∣=42+82​  
∣∣a∣∣≈8.94∣∣a∣∣≈8.94  
  
norm(a)=a∣∣a∣∣norm(a)=∣∣a∣∣a​  
  
norm(a)≈[4,8]8.94norm(a)≈8.94[4,8]​  
  
norm(a)≈[48.94,88.94]norm(a)≈[8.944​,8.948​]  
  
norm(a)≈[0.448,0.895]norm(a)≈[0.448,0.895]

A normalized vector has the property that the sum of the squared components sums to one:  
  
∑i=1nnorm(a)i2=1∑i=1n​norm(a)i2​=1

For instance, for the normalized vectornorm(a)=[0.448,0.895]norm(a)=[0.448,0.895]:  
  
∑i=1nnorm(a)i2=0.4482+0.8952≈1∑i=1n​norm(a)i2​=0.4482+0.8952≈1

Calculating cosine similarity between two normalized vectors is as easy as calculating the dot product between them:

cosine_similarity(a,b)=a⋅b∣∣a∣∣ ∣∣b∣∣cosine_similarity(a,b)=∣∣a∣∣ ∣∣b∣∣a⋅b​  
  
cosine_similarity(a,b)=a∣∣a∣∣⋅b∣∣b∣∣cosine_similarity(a,b)=∣∣a∣∣a​⋅∣∣b∣∣b​  
  
cosine_similarity(a,b)=norm(a)⋅norm(b)cosine_similarity(a,b)=norm(a)⋅norm(b)

Note that many embedding models normalize vectors by default, as this allows cosine similarity or distance to be efficiently computed using the dot product. Since cosine-based comparisons are common and the dot product is faster to compute, storing normalized vectors is a practical choice when only cosine-based comparisons are needed.

##### **Properties**:

- Cosine similarity focuses on the orientation of vectors rather than their magnitude, measuring the cosine of the angle between them.
- It is particularly well-suited for high-dimensional, sparse data, such as text embeddings or term-frequency vectors in natural language processing.
- This metric is invariant to vector length, meaning that scaling a vector up or down does not affect the similarity score.

##### **Use Case**:

- A common use case for cosine similarity is measuring document similarity in natural language processing (NLP), where it helps identify texts with similar content regardless of their length.

---

### 🧠 Choosing the Right Metric

|Metric|Sensitive to Magnitude|Normalized|Best For|
|---|---|---|---|
|L2 Distance|✅ Yes|❌ No|Spatial data, clustering|
|Cosine Distance|❌ No|✅ Yes|Text, embeddings, NLP|
|Dot Product|✅ Yes|❌ No|Neural networks, recommender systems|

---

### 🧪 Practical Considerations

- **Normalization**
    - Normalize vectors if you expect to only need to calculate cosine similarity. For many natural language processing tasks and text embedding models, this is the default option.
- **High-Dimensional Data**
    - L2 distance can suffer from the 'curse of dimensionality.' Consider using a different metric or using a dimensionality reduction technique if the data exhibits high dimensionality.
    - Cosine distance often performs better in high dimensions, and is the default choice in many natural language processing and text-based tasks.
    - Dot product can be computed efficiently using matrix operations, and can be used to calculate cosine similarity if the vectors are normalized.

### Conclusion

Choosing the right distance metric is crucial for effective similarity search. L2 distance works well for continuous, lower-dimensional data where magnitude matters. Cosine distance excels with high-dimensional, sparse data where direction is more important than magnitude. Dot product offers computational efficiency and is useful when both magnitude and direction contribute to similarity. Understanding these trade-offs helps in selecting the most appropriate metric for your specific use case.

## Chroma DB Key Concepts and Architecture
- ChromaDB is a vector database specifically designed to support various retrieval tasks. It offers the following capabilities.
![[Pasted image 20261007232955.png]]
- Storage of embeddings and their metadata to efficiently store and manage vector representations of data.
- Vector search compares vector embeddings to find texts based on semantic similarity using distance metrics such as cosine distance. 
- Full text search to find relevant documents based on lexical or spelling similarity.
- Data storage to store entire documents, not just their embeddings.
- Metadata filtering can be used to narrow down search results based on metadata to improve the accuracy of the data retrieval process.
- And lastly, multimodal retrieval to retrieve and manage multimodal data such as images, audio, and text in a unified manner.
- ChromaDB can be deployed in one of two ways.
	- ChromaDB typically operates using a client-server architecture where the ChromaClient connects to a Chroma server running in a separate process. The server can be launched either via the Chroma command-line interface, including the core Chroma package, or by using a Docker image. The clients, whether local or remote, connect to the server using the HTTP protocol. For Python, Chroma can run in a standalone mode instead of the typical client-server setup.
	- In standalone mode, both the server and client functionalities are run within a single process. This mode is useful for quickly testing Chroma's features or when the server is expected to always run on the same machine as the client.
- The Chroma vector database architecture works in multiple phases. During the first phase, which is optional, you'll obtain embeddings.
	- During this phase, you'll convert text, images, or data into their vector representations using an embedding model. This step is optional because you can offload the embedding step to ChromaDB if you want.
	- In the next phase, you'll create collections. Similar to tables and a relational database, ChromaDB uses collections to store all of its data.
	- The next phase is where you store data within the collections. If you created embeddings outside of ChromaDB, you would have to pass the embeddings to ChromaDB at this step. Otherwise, if you allow ChromaDB to handle embedding, then ChromaDB will calculate and store the embeddings from the documents in the background.
	- Next comes the phase where you perform collection operations. ChromaDB lets you perform various database operations including deleting, updating, or renaming your collections, giving you more options for organizing your data.
	- In the final phase, you query and group data for the most useful information.
- ChromaDB lets users use text or vector queries to find information in groups based on semantic
meaning or textual similarity.
- Moreover, ChromaDB allows users to filter documents on their metadata and document contents.
- ChromaDB supports multiple clients and integrations. The officially supported clients for ChromaDB are Python and JavaScript, and these are maintained by the ChromaCore team. There are also several unofficial community-supported clients for ChromaDB, including Ruby, Java, Go, C Sharp, Rust, and PHP. For more information on these clients and their supported features, visit the Chroma
- Ecosystem Clients page in the Chroma Cookbook at the URL displayed here. ChromaDB can also be integrated with popular frameworks and tools such as LangChain, Llama Index, and OLlama.
- And it provides native integration with embedding models from Hugging Face, Google, and OpenAI.
- Let's take a high-level look at an example of a typical ChromaDB workflow.
	- The first step is to create a collection, which involves giving it a logical name.
	- The next step is to add chunks of text and associated metadata to the collection.
	- When you do this, ChromaDB automatically stores the text and handles the embedding process.
	- Alternatively, if you precomputed the embeddings before this step, you would supply those embeddings here along with the text.
	- Lastly, you query the collection, and ChromaDB returns a list of the most similar results.  Again, ChromaDB handles the embedding of your query automatically, so you don't need to embed the query text before running your query.
	- By default, Chroma uses Euclidean distance to identify the most similar chunks within a collection It also supports cosine distance and dot product calculation.
- Let's take a quick look at the performance features of ChromaDB.
	- ChromaDB offers efficient similarity search capabilities, **as it is optimized for approximate nearest neighbor search**, allowing users to find similar vectors quickly.
	- Internally, Chroma uses an advanced algorithm called the **Hierarchical Navigable Small World,(HNSW)**, for efficiently finding the approximate nearest neighbor according to the chosen distance metric. 
	- ChromaDB also offers good coding practices. The core of ChromaDB was written in Rust, which allows for 3 to 5 times speed improvements in querying and writing operations when compared to a core written in Python.
	- Some of the most common use cases and applications for ChromaDB include the following, building personalized recommender systems based on user preferences, implementing efficient document search engines using vector or full-text search capabilities, retrieving images based on text queries using multimodal retrieval, and providing chatbots with semantic search and retrieval capabilities for context augmentation.
	- In this video, you learned that ChromaDB is a powerful vector database designed for various retrieval tasks. ChromaDB supports multimodal retrieval, metadata filtering, vector search, and full-text search. Deploying ChromaDB can be done using client-server architecture or standalone node. ChromaDB integrates with popular frameworks and supports multiple programming languages. ChromaDB uses an advanced algorithm for approximate nearest neighbor search, which efficiently finds the approximately closest chunks to a query within a collection. And ChromaDB is suitable for a wide range of applications, including recommender systems, document search, image retrieval, and AI-based chatbots. 

## Chroma DB Filtering
Filtering in **Chroma DB** fundamentally differs from traditional SQL-based filtering due to its emphasis on **vector similarity** and flexible **metadata querying**. While SQL databases rely on structured schemas and declarative logic to retrieve exact matches, Chroma DB is designed for **unstructured data** and **semantic search**, making it well-suited for AI-driven applications.
Chroma DB supports two primary types of filtering:

| **Filter Type**        | **Description**                                                                                | **Comparison to SQL**                                                                                     |
| ---------------------- | ---------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| **Metadata Filtering** | Filters based on document metadata, such as `"topic": "history"` or `"date": "2023-01-15"`.    | Similar to SQL `WHERE` clauses, but more flexible and can be combined with vector search.                 |
| **Document Filtering** | Filters based on document content using keyword presence (e.g., `$contains`, `$not_contains`). | Comparable to SQL's `CONTAINS` or `LIKE` operators, but more powerful when integrated with vector search. |
This dual-filtering approach allows Chroma DB to support complex, context-aware queries that go beyond the capabilities of traditional relational databases. Document filtering in Chroma DB is also referred to as **full text search**.
### Metadata Filtering in Chroma DB

Metadata filtering in Chroma DB can be performed by using the `where` parameter inside the `.query()`, `.get()`, or `.delete()` methods. For basic metadata matches, where you want to find only equivalent matches, use the following syntax:

```
where={"key": "value"}
```

For instance, the following code will `get` only those documents within `collection` where the metadata `key` is exactly equal to `value` :

```
collection.get(
     where={"key": "value"}
)
```
Similar syntax can be used within ```.query()``` or `.delete()` methods. For defining even more complex filters, Chroma DB supports the following metadata filtering operators:

```

$eq - equal to (string, int, float)  
$ne - not equal to (string, int, float)  
$gt - greater than (int, float)  
$gte - greater than or equal to (int, float)  
$lt - less than (int, float)  
$lte - less than or equal to (int, float)
```
These operators can be applied using the following syntax, using `$eq` as an example:

`where={"key": {"$eq": "value"}}`
Note that the above is identical to the following:
`where={"key": "value"}`

In other words, not providing an operator is equivalent to using the `$eq` operator. Combining different filters can be achieved using the `$and` and `$or` logical operators as follows:

 `collection.get(`
     `where={`
         `"$and": [`
             `{"key": {"$eq": "value1"}},` 
             `{"key": {"$ne": "value2"}}`
         `]`
     `}`
 `)`
The above would `get` only the documents where `key` is equal to `value1` _and_ `key` is not equal to `value2` from `collection`. Similar syntax can be used for `$or` as well as the `.query()` and `.delete()` methods. Finally, to use lists in filters, use the `$in` and `$nin` operators, where we note that `$nin` stands for "not in":

`where={"key": {"$nin":["value1", "value2"]}}`
The above code will find all documents where `key` is not equal to either `value1` or `value2`.
### Document Filtering in Chroma DB
Document filtering in Chroma DB can be performed by supplying `$contains` or `$not_contains` to the `where_document` parameter inside the `.query()`, `.get()`, or `.delete()` methods using the following syntax:
 `where_document={"$contains":"value"}`
The above would find all documents that contain `value` in the text of the document. Moreover, note that you can combine multiple document filters using the `$and` and `$or` document operators in an analogous way to the metadata filters.
## A full example of metadata and document filtering in Chroma DB
The following presents a full example of metadata and document filtering in Chroma DB.
### Setup

The following commands import `chromadb` and its embedding utilities, then create an embedding function object used to generate vector embeddings:

`import chromadb`
`from chromadb.utils import embedding_functions`

`ef = embedding_functions.SentenceTransformerEmbeddingFunction(`
     `model_name="all-MiniLM-L6-v2"`
 `)`
### Creating Collections
Collections help organize your data in Chroma DB.
#### Create a Collection

 `client = chromadb.Client()`
 `collection = client.create_collection(`
     `name="filter_demo",`
     `metadata={"description": "Used to demo filtering in ChromaDB"},`
     `configuration={`
         `"embedding_function": ef`
     `}`
 `)`
 `print(f"Collection created: {collection.name}")`
**Output:**
`Collection created: filter_demo`
### Adding Documents to Collections

Use `add` to insert documents with optional metadata.

1. `collection.add(`
2.     `documents=[`
3.         `"This is a document about LangChain",`
4.         `"This is a reading about LlamaIndex",`
5.         `"This is a book about Python",`
6.         `"This is a document about pandas",`
7.         `"This is another document about LangChain"`
8.     `],`
9.     `metadatas=[`
10.         `{"source": "langchain.com", "version": 0.1},`
11.         `{"source": "llamaindex.ai", "version": 0.2},`
12.         `{"source": "python.org", "version": 0.3},`
13.         `{"source": "pandas.pydata.org", "version": 0.4},`
14.         `{"source": "langchain.com", "version": 0.5},`
15.     `],`
16.     `ids=["id1", "id2", "id3", "id4", "id5"]`
17. `)`
###  Filter using Metadata
The following finds all documents where the source is "langchain.com":

1. `collection.get(`
2.     `where={"source": {"$eq": "langchain.com"}}`
3. `)`
**output**:

1. `{'ids': ['id1', 'id5'],`
2.  `'embeddings': None,`
3.  `'documents': ['This is a document about LangChain',`
4.   `'This is another document about LangChain'],`
5.  `'uris': None,`
6.  `'included': ['metadatas', 'documents'],`
7.  `'data': None,`
8.  `'metadatas': [{'source': 'langchain.com', 'version': 0.1},`
9.   `{'version': 0.5, 'source': 'langchain.com'}]}`

The above produced correct output, but suppose we were only interested in LangChain. Documents with versions less than 0.3. The following finds all documents where the source is "langchain.com" with versions less than 0.3:

1. `collection.get(`
2.     `where={`
3.         `"$and": [`
4.             `{"source": {"$eq": "langchain.com"}},` 
5.             `{"version": {"$lt": 0.3}}`
6.         `]`
7.     `}`
8. `)`
**Output**:

1. `{'ids': ['id1'],`
2.  `'embeddings': None,`
3.  `'documents': ['This is a document about LangChain'],`
4.  `'uris': None,`
5.  `'included': ['metadatas', 'documents'],`
6.  `'data': None,`
7.  `'metadatas': [{'source': 'langchain.com', 'version': 0.1}]}`

Now, let's make an even more complicated filtering rule, one that combines logical operators with lists in filters. The following retrieves all documents about LangChain and LlamaIndex with a version less than 0.3:

1. `collection.get(`
2.     `where={`
3.         `"$and": [`
4.             `{"source": {"$in": ["langchain.com", "llamaindex.ai"]}},` 
5.             `{"version": {"$lt": 0.3}}`
6.         `]`
7.     `}`
8. `)`

**Output**:
1. `{'ids': ['id1', 'id2'],`
2.  `'embeddings': None,`
3.  `'documents': ['This is a document about LangChain',`
4.   `'This is a reading about LlamaIndex'],`
5.  `'uris': None,`
6.  `'included': ['metadatas', 'documents'],`
7.  `'data': None,`
8.  `'metadatas': [{'source': 'langchain.com', 'version': 0.1},`
9.   `{'source': 'llamaindex.ai', 'version': 0.2}]}`

### Filter using Document Content

Suppose we wanted to find documents that include the word "pandas" in the text. The following performs a full text search for such documents:

1. `collection.get(`
2.     `where_document={"$contains":"pandas"}`
3. `)`
**Output**:
4. `{'ids': ['id4'],`
5.  `'embeddings': None,`
6.  `'documents': ['This is a document about pandas'],`
7.  `'uris': None,`
8.  `'included': ['metadatas', 'documents'],`
9.  `'data': None,`
10.  `'metadatas': [{'source': 'pandas.pydata.org', 'version': 0.4}]}`

**Document filtering is case-sensitive** in Chroma DB. Therefore, searching for "Pandas" will not find any documents.
### Combine Metadata and Document Content Filters

Of course, we can combine metadata and document filters. The following looks for all documents containing "LangChain" or "Python" with version numbers greater than 0.1:

1. `collection.get(`
2.     `where={"version": {"$gt": 0.1}},`
3.     `where_document={`
4.         `"$or": [`
5.             `{"$contains": "LangChain"},`
6.             `{"$contains": "Python"}`
7.         `]`
8.     `}`
9. `)`

**Output**:

1. `{'ids': ['id3', 'id5'],`
2.  `'embeddings': None,`
3.  `'documents': ['This is a book about Python',`
4.   `'This is another document about LangChain'],`
5.  `'uris': None,`
6.  `'included': ['metadatas', 'documents'],`
7.  `'data': None,`
8.  `'metadatas': [{'version': 0.3, 'source': 'python.org'},`
9.   `{'source': 'langchain.com', 'version': 0.5}]}`


