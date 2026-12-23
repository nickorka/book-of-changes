from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_ecr as ecr,
    aws_elasticloadbalancingv2 as elbv2,
    aws_certificatemanager as acm,
    aws_elasticloadbalancingv2_targets as elbv2_targets,
    aws_applicationautoscaling as appscaling,
    aws_cloudwatch_actions as cloudwatch_actions,
    aws_cloudfront as cloudfront,
    aws_cloudfront_origins as origins,
    aws_cloudwatch as cloudwatch,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_ssm as ssm,
)
from constructs import Construct


class BookOfChangesCdkStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        minutes_to_terminate = 3

        vpc = ec2.Vpc(self, "BookOfChangesVpc", max_azs=2)
        cluster = ecs.Cluster(self, "BookOfChangesCluster", vpc=vpc)

        # Certificate for HTTPS
        certificate = acm.Certificate.from_certificate_arn(
            self, "BookOfChangesCert",
            certificate_arn="arn:aws:acm:us-east-1:905418193111:certificate/871c8964-b5bc-4861-b8be-5a90f7fb1f25"
        )

        image = ecs.ContainerImage.from_ecr_repository(
            ecr.Repository.from_repository_arn(self, "BookOfChangesRepo",
                                               "arn:aws:ecr:us-east-1:905418193111:repository/book-of-changes-repo"),
            tag="book-of-changes-image-1"
        )

        task_definition = ecs.FargateTaskDefinition(self, "TaskDef", memory_limit_mib=512, cpu=256)
        task_definition.add_container("BookOfChangesContainer",
                                      image=image,
                                      port_mappings=[ecs.PortMapping(container_port=8501)]
                                      )

        service = ecs.FargateService(
            self,
            "BookOfChangesService",
            cluster=cluster,
            task_definition=task_definition,
            desired_count=1
        )

        alb = elbv2.ApplicationLoadBalancer(self, "BookOfChangesALB", vpc=vpc, internet_facing=True)

        fargate_tg = elbv2.ApplicationTargetGroup(
            self, "FargateTG",
            port=8501,
            vpc=vpc,
            target_type=elbv2.TargetType.IP,
            protocol=elbv2.ApplicationProtocol.HTTP,
            # health_check=elbv2.HealthCheck(
            #     enabled=True,
            #     healthy_threshold_count=2,
            #     unhealthy_threshold_count=2,
            #     timeout=Duration.seconds(5),
            #     interval=Duration.seconds(30),
            #     path="/health"
            # )
        )
        service.attach_to_application_target_group(fargate_tg)

        # Store cluster and service names in SSM
        ssm.StringParameter(
            self, "BocEnvCluster",
            parameter_name="/boc-env/cluster-name",
            string_value=cluster.cluster_name
        )

        ssm.StringParameter(
            self, "BocEnvService",
            parameter_name="/boc-env/service-name",
            string_value=service.service_name
        )

        scale_up_lambda = lambda_.Function(
            self,
            "BookOfChangesScaleUpLambda",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="index.handler",
            code=lambda_.Code.from_inline("""
import boto3
def handler(event, context):
    ssm = boto3.client('ssm')
    ecs = boto3.client('ecs')
    
    cluster = ssm.get_parameter(Name='/boc-env/cluster-name')['Parameter']['Value']
    service = ssm.get_parameter(Name='/boc-env/service-name')['Parameter']['Value']
    
    # Check current task status
    tasks = ecs.list_tasks(cluster=cluster, serviceName=service)['taskArns']
    
    if tasks:
        task_details = ecs.describe_tasks(cluster=cluster, tasks=tasks)['tasks']
        # print(f'Task details: {task_details}')
        running_tasks = [t for t in task_details if t['lastStatus'] == 'RUNNING']
        
        if running_tasks:
            # Redirect to root if task is running
            print('Task is Running. Redirect to root')
            return {
                'statusCode': 302,
                'headers': {'Location': '/'},
                'body': ''
            }
            
    print('Starting a task')
    
    # Scale up only if no running tasks
    ecs.update_service(cluster=cluster, service=service, desiredCount=1)
    
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'text/html',
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma': 'no-cache',
            'Expires': '0'
        },
        'body': '<h1>Starting...</h1><script>setTimeout(() => window.location.href = window.location.href + "?t=" + Date.now(), 30000);</script>'
    }
"""))
        # 'body': '<h1>Starting...</h1><script>setTimeout(() => location.reload(), 30000);</script>'

        scale_up_lambda.role.add_to_principal_policy(
            iam.PolicyStatement(actions=["ssm:GetParameter"], resources=["arn:aws:ssm:*:*:parameter/boc-env/*"])
        )
        scale_up_lambda.role.add_to_principal_policy(
            iam.PolicyStatement(actions=["ecs:UpdateService", "ecs:ListTasks", "ecs:DescribeTasks"], resources=["*"])
        )


        lambda_tg = elbv2.ApplicationTargetGroup(
            self, "LambdaTG",
            targets=[elbv2_targets.LambdaTarget(scale_up_lambda)], vpc=vpc
        )


        listener = alb.add_listener(
            "BookOfChangesListener",
            port=443,
            certificates=[certificate],
            default_action=elbv2.ListenerAction.forward([fargate_tg])
        )

        listener.add_action("ScaleUpAction",
                            priority=100,
                            conditions=[elbv2.ListenerCondition.path_patterns(["/scale-up"])],
                            action=elbv2.ListenerAction.forward([lambda_tg])
                            )

        alb.add_listener(
            "HttpListener",
            port=80,
            default_action=elbv2.ListenerAction.forward([fargate_tg])
        ).add_action("HttpScaleUpAction",
                     priority=100,
                     conditions=[elbv2.ListenerCondition.path_patterns(["/scale-up"])],
                     action=elbv2.ListenerAction.forward([lambda_tg])
                     )


        distribution = cloudfront.Distribution(
            self, "BookOfChangesDistribution",
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.LoadBalancerV2Origin(alb, protocol_policy=cloudfront.OriginProtocolPolicy.HTTP_ONLY),
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                cached_methods=cloudfront.CachedMethods.CACHE_GET_HEAD_OPTIONS,
                allowed_methods=cloudfront.AllowedMethods.ALLOW_ALL,
                origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER
            ),
            additional_behaviors={
                "/scale-up": cloudfront.BehaviorOptions(
                    origin=origins.LoadBalancerV2Origin(alb, protocol_policy=cloudfront.OriginProtocolPolicy.HTTP_ONLY),
                    viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
                    cache_policy=cloudfront.CachePolicy.CACHING_DISABLED,
                    origin_request_policy=cloudfront.OriginRequestPolicy.ALL_VIEWER
                )
            },
            certificate=certificate,
            domain_names=["*.orkasai.com"],  # Replace with your actual domain
            error_responses=[
                cloudfront.ErrorResponse(
                    http_status=502,
                    response_page_path="/scale-up",
                    ttl=Duration.seconds(0)
                ),
                cloudfront.ErrorResponse(
                    http_status=503,
                    response_page_path="/scale-up",
                    ttl=Duration.seconds(0)
                ),
                cloudfront.ErrorResponse(
                    http_status=504,
                    response_page_path="/scale-up",
                    ttl=Duration.seconds(0)
                )
            ]
        )



        CfnOutput(self, "CloudFrontURL", value=distribution.distribution_domain_name)

        # Auto Scaling with scalable dimension
        scalable_target = appscaling.ScalableTarget(
            self, "ServiceScalableTarget",
            service_namespace=appscaling.ServiceNamespace.ECS,
            scalable_dimension="ecs:service:DesiredCount",
            resource_id=f"service/{cluster.cluster_name}/{service.service_name}",
            min_capacity=0,
            max_capacity=1
        )

        scale_in_alarm = cloudwatch.Alarm(
            self, "TerminationAlarm",
            metric=alb.metrics.request_count(
                period=Duration.minutes(minutes_to_terminate)
            ),
            threshold=0,
            evaluation_periods=minutes_to_terminate,
            datapoints_to_alarm=minutes_to_terminate,
            comparison_operator=cloudwatch.ComparisonOperator.LESS_THAN_OR_EQUAL_TO_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.BREACHING
        )

        # Step Scaling Policy for scale out
        step_scaling_config = appscaling.CfnScalingPolicy.StepScalingPolicyConfigurationProperty(
            adjustment_type='ExactCapacity',
            step_adjustments=[
                appscaling.CfnScalingPolicy.StepAdjustmentProperty(
                    scaling_adjustment=0,
                    metric_interval_upper_bound=0
                )
            ]
        )
        scaling_polycy = appscaling.CfnScalingPolicy(
            self, 'ScalingPolicy',
            policy_name='EcsScaleToZeroPolicy',
            scaling_target_id=scalable_target.scalable_target_id,
            policy_type='StepScaling',
            step_scaling_policy_configuration=step_scaling_config
        )

        scale_in_alarm.node.default_child.alarm_actions = [scaling_polycy.attr_arn]

        CfnOutput(self, "LoadBalancerDNS", value=alb.load_balancer_dns_name)
