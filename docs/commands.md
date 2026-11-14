# Check Redis logs
docker logs axiom-redis

# Restart Redis if needed
docker restart axiom-redis

# Stop Redis
docker stop axiom-redis

# Start Redis again
docker run -d --name axiom-vectordb -p 6379:6379 -p 8001:8001 redis/redis-stack:latest
docker start axiom-redis

# Remove Redis container (careful!)
docker rm -f axiom-redis

# Run fresh Redis with persistent volume
docker run -d \
  --name axiom-redis \
  -p 6379:6379 \
  -v axiom_redis_data:/data \
  redis:alpine redis-server --appendonly yes

# To run SQL queries:
  docker exec -it axiom_postgres psql -U axiom -d axiom_dev
  SELECT id, title, verdict FROM thoughts;

# to run docker-redis for testing
docker exec -it axiom-redis redis-cli

# get keys
keys * 

python -m uvicorn app:app --reload

docker-compose up -d



 docker run -d --name test-fit -p 8000:8000 --memory="512m" --cpus="0.1" axiom-hosting-fit
8f85f71bd8a65f8c9bbcef8f4bfa22fa6a19a18d19b31dfb338f1e06743ee3dc
(base) PS C:\temp\hosting_fit> docker stats test-fit --no-stream
CONTAINER ID   NAME       CPU %     MEM USAGE / LIMIT   MEM %     NET I/O   BLOCK I/O   PIDS
8f85f71bd8a6   test-fit   0.00%     0B / 0B             0.00%     0B / 0B   0B / 0B     0
(base) PS C:\temp\hosting_fit> 








# running the container with 512 mb limit 
Step-by-Step Actions to Take Now
Open PowerShell and run these commands one at a time:

Step 1: Run the container with the 512 MB limit
PowerShell
docker run --rm -d --name fit512 --memory=512m --memory-swap=512m --cpus=0.1 -p 8000:8000 axiom-hosting-fit
Step 2: Open a second PowerShell window and check stats
In a new PowerShell window, run:

PowerShell
docker stats fit512 --no-stream
Step 3: Send 50 test requests to measure it
Back in your first PowerShell window, run this loop to send test traffic:

PowerShell
1..50 | ForEach-Object { Invoke-RestMethod -Uri "http://localhost:8000/" -ErrorAction SilentlyContinue | Out-Null }
Step 4: Check if it survived (OOM status)
Run this to see if the 512 MB limit killed the container or if it passed successfully:

PowerShell
docker inspect fit512 --format "OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}"
Step 5: Clean up
PowerShell
docker stop fit512