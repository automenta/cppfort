FROM python:3.11-slim

WORKDIR /app
COPY . /app

RUN pip install -r requirements_harness.txt

# Expose metrics
EXPOSE 8080

# Volume for workspace/Git
VOLUME ["/workspace"]

CMD ["python", "train_hrm_cpp2.py", "--daemon", "--continuous", "--epochs", "1", "--poll-interval", "30", "--workspace", "/workspace"]

# Build: docker build -t hrm-alpha .
# Run: docker run -p 8080:8080 -v /Users/jim/work/cppfort:/workspace hrm-alpha
