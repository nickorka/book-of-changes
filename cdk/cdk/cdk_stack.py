from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_ecs_patterns as ecs_patterns,
    aws_ecr as ecr,
    aws_certificatemanager as acm,
    aws_elasticloadbalancingv2 as elbv2,
)
from constructs import Construct

class BookOfChangesCdkStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # VPC
        vpc = ec2.Vpc(self, "BookOfChangesVpc", max_azs=2)

        # ECS Cluster
        cluster = ecs.Cluster(self, "BookOfChangesCluster", vpc=vpc)

        # Certificate for HTTPS (replace with your domain)
        certificate = acm.Certificate.from_certificate_arn(
            self, "BookOfChangesCert",
            certificate_arn="arn:aws:acm:us-east-1:905418193111:certificate/871c8964-b5bc-4861-b8be-5a90f7fb1f25"
        )

        # Fargate Service with ALB
        service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self, "BookOfChangesService",
            cluster=cluster,
            memory_limit_mib=512,
            cpu=256,
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=ecs.ContainerImage.from_ecr_repository(
                    repository=ecr.Repository.from_repository_arn(
                        self, "BookOfChangesRepo",
                        "arn:aws:ecr:us-east-1:905418193111:repository/book-of-changes-repo"
                    ),
                    tag="book-of-changes-image-2"
                ),
                container_port=8501,
            ),
            public_load_balancer=True,
            desired_count=1,
            protocol=elbv2.ApplicationProtocol.HTTPS,
            certificate=certificate,
        )
