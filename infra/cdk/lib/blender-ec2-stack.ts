// one blender gpu instance, the same design as provision/launch.sh and the cloudformation sample in
// infra/cloudformation/blender-ec2.yaml. parameter names match that template, except the image: cdk resolves the
// ssm parameter in code, so the stack has no ImageId parameter.
import * as fs from 'fs';
import * as path from 'path';
import * as cdk from 'aws-cdk-lib';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import * as iam from 'aws-cdk-lib/aws-iam';
import { Construct } from 'constructs';

const AMI_PARAMETER =
  '/aws/service/deeplearning/ami/x86_64/base-oss-nvidia-driver-gpu-amazon-linux-2023/latest/ami-id';

// infra/cdk/lib -> repo root. the files are read at synth time, so the instance runs the same first-boot script
// and the driver policy matches iam/driver-policy.json.
const REPO_ROOT = path.resolve(__dirname, '..', '..', '..');

export class BlenderEc2Stack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    const instanceName = new cdk.CfnParameter(this, 'InstanceName', {
      type: 'String',
      default: 'blender-ec2',
      description: 'value of the Name tag on the instance and the root volume.',
    });
    const projectTag = new cdk.CfnParameter(this, 'ProjectTag', {
      type: 'String',
      default: 'blender-on-aws',
      description: 'value of the Project tag on the instance and the root volume.',
    });
    const bucketName = new cdk.CfnParameter(this, 'BucketName', {
      type: 'String',
      allowedPattern: '^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$',
      constraintDescription: 'must be a lowercase s3 bucket name.',
      description: 'bucket the instance and the driver role read and write under blender-ec2/.',
    });
    const subnetId = new cdk.CfnParameter(this, 'SubnetId', {
      type: 'AWS::EC2::Subnet::Id',
      description: 'subnet with a route out (public ip or nat), so first boot can download blender.',
    });
    const instanceType = new cdk.CfnParameter(this, 'InstanceType', {
      type: 'String',
      default: 'g5.2xlarge',
      allowedValues: ['g5.xlarge', 'g5.2xlarge'],
      description: 'g5.2xlarge has 32 gb of ram. a spot instance cannot change type later.',
    });
    const marketType = new cdk.CfnParameter(this, 'MarketType', {
      type: 'String',
      default: 'spot',
      allowedValues: ['spot', 'ondemand'],
      description: 'spot uses a persistent request that stops on interruption. ondemand launches a standard instance.',
    });

    const isSpot = new cdk.CfnCondition(this, 'IsSpot', {
      expression: cdk.Fn.conditionEquals(marketType.valueAsString, 'spot'),
    });

    // the instance role: ssm for send-command, and s3 on one prefix for the job tarballs.
    const instanceRole = new iam.Role(this, 'BlenderInstanceRole', {
      assumedBy: new iam.ServicePrincipal('ec2.amazonaws.com'),
      managedPolicies: [iam.ManagedPolicy.fromAwsManagedPolicyName('AmazonSSMManagedInstanceCore')],
      inlinePolicies: {
        'job-tarballs': new iam.PolicyDocument({
          statements: [
            new iam.PolicyStatement({
              sid: 'JobTarballs',
              actions: ['s3:GetObject', 's3:PutObject', 's3:AbortMultipartUpload'],
              resources: [`arn:${cdk.Aws.PARTITION}:s3:::${bucketName.valueAsString}/blender-ec2/*`],
            }),
          ],
        }),
      },
    });

    const instanceProfile = new iam.CfnInstanceProfile(this, 'BlenderInstanceProfile', {
      roles: [instanceRole.roleName],
    });

    // the narrow driver policy: the same statements as iam/driver-policy.json, with the placeholders filled in.
    const driverJson = fs
      .readFileSync(path.join(REPO_ROOT, 'iam', 'driver-policy.json'), 'utf8')
      .replace(/<region>/g, cdk.Aws.REGION)
      .replace(/<account-id>/g, cdk.Aws.ACCOUNT_ID)
      .replace(/<bucket>/g, bucketName.valueAsString);
    const driverPolicy = new iam.ManagedPolicy(this, 'DriverPolicy', {
      description: 'start, stop and send commands to instances tagged gpu-pool=true, and job tarball access.',
      document: iam.PolicyDocument.fromJson(JSON.parse(driverJson)),
    });

    // the ssm parameter is resolved by cloudformation at deploy time (AWS::SSM::Parameter::Value<AWS::EC2::Image::Id>).
    const image = ec2.MachineImage.fromSsmParameter(AMI_PARAMETER, { os: ec2.OperatingSystemType.LINUX });
    const userData = fs.readFileSync(path.join(REPO_ROOT, 'provision', 'user-data.sh'), 'utf8');

    const launchTemplate = new ec2.CfnLaunchTemplate(this, 'BlenderLaunchTemplate', {
      launchTemplateData: {
        imageId: image.getImage(this).imageId,
        instanceType: instanceType.valueAsString,
        iamInstanceProfile: { name: instanceProfile.ref },
        blockDeviceMappings: [
          {
            deviceName: '/dev/xvda',
            ebs: { volumeSize: 100, volumeType: 'gp3', deleteOnTermination: true },
          },
        ],
        metadataOptions: { httpTokens: 'required', httpEndpoint: 'enabled' },
        instanceMarketOptions: cdk.Fn.conditionIf(
          isSpot.logicalId,
          {
            MarketType: 'spot',
            SpotOptions: { SpotInstanceType: 'persistent', InstanceInterruptionBehavior: 'stop' },
          },
          cdk.Aws.NO_VALUE,
        ),
        tagSpecifications: [
          {
            resourceType: 'volume',
            tags: [
              { key: 'Name', value: instanceName.valueAsString },
              { key: 'Project', value: projectTag.valueAsString },
            ],
          },
        ],
        userData: cdk.Fn.base64(userData),
      },
    });

    const instance = new ec2.CfnInstance(this, 'BlenderInstance', {
      launchTemplate: {
        launchTemplateId: launchTemplate.ref,
        version: launchTemplate.attrLatestVersionNumber,
      },
      subnetId: subnetId.valueAsString,
      tags: [
        { key: 'Name', value: instanceName.valueAsString },
        { key: 'Project', value: projectTag.valueAsString },
        { key: 'gpu-pool', value: 'true' },
      ],
    });

    new cdk.CfnOutput(this, 'InstanceId', {
      description: 'id of the blender ec2 instance. pass the id to bin/blender-ec2 as BLENDER_EC2_INSTANCE_ID.',
      value: instance.ref,
    });
    new cdk.CfnOutput(this, 'InstanceProfileName', {
      description: 'instance profile name, for the launch template or for provision/launch.sh.',
      value: instanceProfile.ref,
    });
    new cdk.CfnOutput(this, 'DriverPolicyArn', {
      description: 'managed policy a restricted session role attaches.',
      value: driverPolicy.managedPolicyArn,
    });
  }
}
