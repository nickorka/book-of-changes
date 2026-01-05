aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 905418193111.dkr.ecr.us-east-1.amazonaws.com
aws ecr create-repository --repository-name book-of-changes-repo || true
docker build --platform "linux/amd64" --rm -t 905418193111.dkr.ecr.us-east-1.amazonaws.com/book-of-changes-repo:book-of-changes-image-2 .
docker push 905418193111.dkr.ecr.us-east-1.amazonaws.com/book-of-changes-repo:book-of-changes-image-2
