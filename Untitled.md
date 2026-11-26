## **Start a disposable Linux container**

Open **PowerShell** (not Anaconda Prompt). Run this exact command:
```
docker run -it --rm python:3.14 bash
What this does:

- `docker run` — creates and starts a container.
- `-it` — gives us an interactive terminal.    
- `--rm` — removes the container when we exit.    
- `python:3.14` — uses the official Python 3.14 image.    
- `bash` — opens a Linux Bash shell inside the container.
    
Docker will download the image if it is not already cached.
```
You should then see a prompt similar to:
```
root@<container-id>:/#
### **To verify that we are inside the container run**:
python --version
```
python --version
```
```