#!/usr/bin/env node
// entry point for the blender instance cdk sample. the stack is environment-agnostic: synth needs no account.
import * as cdk from 'aws-cdk-lib';
import { BlenderEc2Stack } from '../lib/blender-ec2-stack';

const app = new cdk.App();
new BlenderEc2Stack(app, 'BlenderEc2Stack', {
  description: 'one blender gpu instance on ec2 over ssm, from provision/launch.sh. see docs/infrastructure-as-code.md',
});
