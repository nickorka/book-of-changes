#!/usr/bin/env python3
import os

import aws_cdk as cdk

from cdk.cdk_stack import BookOfChangesCdkStack


app = cdk.App()
BookOfChangesCdkStack(app, "BookOfChangesCdkStack",
    env=cdk.Environment(account='905418193111', region='us-east-1'),
    )

app.synth()
