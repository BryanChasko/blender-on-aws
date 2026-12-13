#!/usr/bin/env node
// entry point for the blender box cdk sample. the stack is environment-agnostic: synth needs no account.
import * as cdk from 'aws-cdk-lib';
import { BlenderBoxStack } from '../lib/blender-box-stack';

const app = new cdk.App();
new BlenderBoxStack(app, 'BlenderBoxStack', {
  description: 'one blender gpu box on ec2 over ssm, from provision/launch.sh. see docs/infrastructure-as-code.md',
});
