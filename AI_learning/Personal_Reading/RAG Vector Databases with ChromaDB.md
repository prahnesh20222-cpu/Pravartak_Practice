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
impl_example1:
imple_example2:
topics: RAG, ChromaDB, similarity search, vectors
retrieved_at:
---
## ## Vector Database Concepts
Welcome to this video, where you will explore essential vector database concepts.
Traditional databases have been the standard for data management.
With the availability of increasingly complex data types, the need for a more advanced solution
has led to the development of vector databases.
After watching this video, you will be able to discuss the importance of vector databases,
describe vector database characteristics, and explain vectors and their elements.
Companies use vector databases as libraries to find information, mine data, and teach
computers how to learn.
**Vector databases simplify data storage, organization, and retrieval by organizing data points in**
**a multidimensional space based on their proximity.**
You can retrieve vector data representations from their databases to perform analytical
tasks such as **grouping items, classifying items, and suggesting relationships among**
**items.**
Let's take a closer look at these uses.
Vector databases handle complex data types and the analysis of nontraditional data, including
relationship data such as social likes, geospatial data, and genomic data, which are difficult
for traditional systems to store and manage.
When using traditional databases, these data types often need a lot of preprocessing and
transformation.
**Vector databases are great at handling complex data types for easy storage, fast retrieval,**
**and complex data analysis.**
Vector databases can quickly and accurately locate related items, **known as a similarity**
**search**, based on each database item's proximity to each other in the high-dimensional space
where the vectors represent data.
Similarity searches are essential for finding images and sounds, receiving and providing
suggestions or recommendations, and genetic analysis.
Vector databases use **techniques including distributed computing, indexing, and parallel**
**processing** to quickly manage big data sets and process queries.
Whether your domain is biology, healthcare, e-commerce, social media, or traffic planning,
your industry depends on the ability to store and analyze enormous amounts of data quickly.
Vector databases can help with climate analysis, calculating patient outcomes, delivering product
recommendations, sharing social connection suggestions, and conducting traffic analysis.
Vector databases are an integral component of machine learning and artificial intelligence
AI systems.
They are a natural way to store and explore machine learning data.
Vector databases easily integrate into machine learning pipelines and speed up the creation
and release of AI-powered apps.
All relational databases store information in the form of tables.
**At its core, a vector database stores data as high-dimensional vector data, also referred**
**to as vectors.**
Vectors are mathematical objects that are defined by their size and direction.
Vectors can represent many kinds of data, including images, sounds, text files, pattern
data, map data, genomic information, and others.
**A vector in a vector database is a mathematical way to show data points in a place with more**
**than one dimension.**
A vector, an array of numerical values that relate to different features or attributes
of the data, is used to show each data point.
Each numerical point is a dimension.
For example, suppose you are looking for books on an online platform.
The platform contains multiple books or novels based on fiction, nonfiction, and science
fiction.
Now, see how you can represent these books in terms of vectors.
For example, a fiction book uses vector numbers of 1, 350, 2003, and 4.5.
A nonfiction book uses vector numbers such as 2, 250, 2015, and 4.8.
And a science fiction book uses vector numbers of 3, 400, 1990, and 4.2.
Here, the first number represents the genre.
For example, the number 1 is for fiction, the number 2 is for nonfiction, and the number
3 is for science fiction.
The second number represents the number of pages in the book.
The third number represents the book's publication year.
And the fourth number represents the book's average rating.
Next, let's say you are interested in science fiction books with approximately 200 pages
and ratings between 4.7 and 5.0.
Next, review the list of science fiction books available online.
Book 1 contains vector values of 1, 180, 2010, 4.6.
Book 2 contains vector values of 1, 220, 2005, 4.8.
Book 3 contains vector values of 1, 210, 2015, 4.9.
Book 4 contains vector values of 1, 190, 2018, 4.7.
And Book 5 contains vector values of 1, 200, 2012, 4.5.
Rather than searching the entire platform, these vector points provide a better experience
and help you locate science fiction books with approximately 200 pages with a rating
between 4.7 and 5.0.
In this video, you learned that **vector databases simplify data storage, organization, and retrieval**
**of complex data types, including images, likes, sounds, text files, pattern data, map data,**
**genomic information, and others.**
You can use vector databases for analysis tasks that group items, classify items, and
suggest relationships among items.
Vector databases, an integral part of machine learning and for data in diverse domains,
offer high performance and scalability.
Vector databases store data as mathematical objects defined by size and direction.
Vector databases use distributed computing, indexing, and parallel processing techniques
to quickly manage big data sets and process queries.
A vector is an array of numerical values relating to different features or data attributes.

## Vector Databases Versus Traditional Databases
### Vector databases
A vector database is a specialized database designed to store and query vectorized data rapidly. Unlike conventional databases, which organize data in tables, a vector database represents data as vectors in a multi-dimensional space. These vectors encapsulate essential attributes of the items they represent, making vector databases ideal for tasks requiring similarity searches, nearest neighbor queries, and assessing distances or similarities between vectors.
### Vector databases data storage

Vector databases store data formatted so that numerical vectors depict each data item. These numbers signify various attributes or features of the object, with each vector dimension corresponding to a specific attribute. For instance, in an image database, each image may be represented as a vector of pixel values, while a text database might represent each piece of text as a vector of word frequencies.
In the following illustration you can see that you can take images, text (including text strings), and audio, then apply the appropriate transformer to create vector embeddings, and then store the data in vector databases for further use.

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/_sma9Q7csaH8Wr1F_nSftg/200754-008-Vector-DB-reading-image1.png)

### Vector libraries

Vector libraries within in-memory vector databases. Besides libraries, Vector databases use pre-configured algorithms to store and update data. You'll find commercially available vector libraries for similarity. In contrast, vector databases have full CRUD (create, read, update, and delete) capabilities. Additionally, vector databases are often a part of enterprise-level production deployments.

## Relational database organization

A relational database organizes data into tables, utilizing rows and columns. Relational databases use structured query language (SQL) for data querying and manipulation, adhering to the relational model. Relational databases excel in managing structured data where relationships between different entities are well-defined.

## Relational database data storage

Relational databases store data in tables, each representing a distinct entity or relationship.

Each row in a table corresponds to a record, while each column represents a property or attribute. Tables contain data and get connected, having relationships. With other tables using keys, such as main and foreign keys.

In a relational database, users can perform transactions, queries, and internal processes on stored data or objects (database files) within rows and columns of tables.

![](https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/PrkzwPQoWDr1WbpY8DSV6A.png)

The database structures data in these tables and establishes connections between the tables using keys identified as primary and foreign keys. A relational database query manipulates the rows and columns using SELECT, INSERT, UPDATE, and DELETE operations.

## Vector and relational databases compared

Check out this comparative table to understand the distinctions between vector and relational databases, which is crucial for selecting the appropriate database type for specific needs.

| Function                      | Traditional databases                                                                                                    | Vector databases                                                                                                                                                           |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Data Representation**       | Traditional databases organize data in a structured format using tables, rows, and columns, ideal for relational data.   | Vector databases represent data as multi-dimensional vectors, efficiently encoding complex and unstructured data like images, text, and sensor data.                       |
| **Data Search and Retrieval** | SQL queries are suited for traditional databases with structured data.                                                   | Vector databases specialize in similarity searches and retrieving vectorized data, facilitating tasks like image retrieval, recommendation systems, and anomaly detection. |
| **Indexing**                  | Traditional databases employ indexing methods like B-trees for efficient data retrieval.                                 | Vector databases use indexing structures like metric trees and hashing suited for high-dimensional spaces, enhancing nearest-neighbor searches and similarity assessments. |
| **Scalability**               | Scaling traditional databases can be challenging, often requiring resource augmentation or data sharding.                | Vector databases are designed for scalability, especially in handling large datasets and similarity searches, using distributed architectures for horizontal scaling.      |
| **Applications**              | Traditional databases are pivotal in business applications and transactional systems where structured data is processed. | Vector databases shine in analyzing vast datasets, supporting fields like scientific research, natural language processing, and multimedia analysis.                       |