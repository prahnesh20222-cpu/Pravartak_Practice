---
document_id: production_ready_RAG
title: Production ready RAG
document_version: 1
source_type:
source_file:
source:
session_type:
course:
session_dates:
  - 2026-10-24
language: en
technical_depth:
topics:
  - 
rag_ready: false
source_url:
retrieved_at:
speaker_names_preserved:
transcript_cleaned:
---

# FastAPI implementation
## Singleton Pattern
What is sigleton pattern in the context of a python code?
The Singleton pattern is a software design pattern that ensures a class has only one instance and provides a common way to access that instance.
In Python, it is often used for configuration objects, database connection managers, and shared application services.
### 1. Example without the Singleton pattern

```
class Settings:    def __init__(self):        self.debug = Truesettings1 = Settings()settings2 = Settings()print(settings1 is settings2)  # False
```

Each call to `Settings()` creates a new object. The two variables refer to different objects.

### 2. A common Python approach: module-level instance

Consider a configuration file:

```
# config.pyclass Settings:    def __init__(self):        self.debug = True        self.model = "qwen3"settings = Settings()
```

Other modules can import the same instance:

```
from config import settingsprint(settings.model)
```

When Python imports `config`, it executes the module and creates `settings`. Python caches the imported module, so subsequent imports in the same interpreter normally reuse that module and its `settings` object.

config.py

Creates one `settings` object

module_a.py

Imports `settings`

module_b.py

Imports `settings`

Both modules normally refer to the same object in the same Python process.

This is a common Python way to achieve singleton-like behaviour. It does not prevent someone from creating another `Settings()` instance directly.

### 3. Why is this useful in an application?

Suppose a RAG application has these settings:

- Embedding model name
    
- Vector database connection details
    
- Chunk size
    
- Retrieval threshold
    
- Semantic cache settings
    

Instead of creating a separate configuration object in every module, the application can import one shared instance.

Benefits include:

- One common source for configuration values.
    
- Less repeated object creation.
    
- Consistent settings across modules.
    
- Easier maintenance.
    

### 4. Is a Singleton always necessary?

No. A Singleton can make testing harder if many components depend on shared mutable state. It can also create problems if different requests need different configurations.

For many Python applications, a module-level instance is sufficient. A stricter Singleton implementation is only needed when the application must enforce that a class cannot have multiple instances.

Key distinction: A Singleton is a design pattern. Importing a module-level object is one simple Python technique for obtaining singleton-like behaviour; it is not a guarantee that the class can have only one instance.
![[Pasted image 20261024133249.png]]