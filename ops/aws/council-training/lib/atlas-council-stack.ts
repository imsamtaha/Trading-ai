import * as path from "path";
import { CfnOutput, Duration, RemovalPolicy, Stack, StackProps } from "aws-cdk-lib";
import { Construct } from "constructs";
import * as s3 from "aws-cdk-lib/aws-s3";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as events from "aws-cdk-lib/aws-events";
import * as targets from "aws-cdk-lib/aws-events-targets";
import * as logs from "aws-cdk-lib/aws-logs";

export class AtlasCouncilTrainingStack extends Stack {
  constructor(scope: Construct, id: string, props?: StackProps) {
    super(scope, id, props);

    const bucket = new s3.Bucket(this, "PrivatePaperResearch", {
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      encryption: s3.BucketEncryption.S3_MANAGED,
      enforceSSL: true,
      versioned: true,
      removalPolicy: RemovalPolicy.RETAIN,
      autoDeleteObjects: false,
    });
    const worker = new lambda.Function(this, "CouncilResearchOnly", {
      runtime: lambda.Runtime.PYTHON_3_12,
      architecture: lambda.Architecture.ARM_64,
      handler: "handler.lambda_handler",
      code: lambda.Code.fromAsset(path.join(__dirname, "..", ".asset")),
      memorySize: 256,
      timeout: Duration.seconds(60),
      // The daily EventBridge rule is the only trigger. Do not reserve
      // concurrency: accounts with a Lambda quota of 10 cannot reserve one
      // while AWS enforces its 10-unit unreserved concurrency minimum.
      environment: {
        ATLAS_COUNCIL_BUCKET: bucket.bucketName,
        ATLAS_ENVIRONMENT: "paper",
        ATLAS_LIVE_TRADING: "false",
        ATLAS_DEMO_ORDER_EXECUTION: "false",
        ATLAS_REAL_MONEY_EXECUTION: "false",
        ATLAS_AUTO_EXECUTION_ENABLED: "false",
      },
    });
    // Use a dedicated log group instead of the CDK log-retention custom
    // resource, keeping the research stack self-contained and auditable.
    new logs.LogGroup(this, "CouncilResearchLogs", {
      logGroupName: `/aws/lambda/${worker.functionName}`,
      retention: logs.RetentionDays.TWO_WEEKS,
      removalPolicy: RemovalPolicy.RETAIN,
    });
    bucket.grantRead(worker, "paper/atlas_council_training.jsonl");
    bucket.grantPut(worker, "research/council-training/sessions/*");
    new events.Rule(this, "DailyResearchSchedule", {
      description: "One isolated Council PAPER challenger research review per day; no trading or live model promotion",
      schedule: events.Schedule.rate(Duration.days(1)),
      enabled: true,
      targets: [new targets.LambdaFunction(worker, { retryAttempts: 0 })],
    });
    new CfnOutput(this, "PrivateResearchBucket", {
      value: bucket.bucketName,
      description: "Upload settled PAPER-only journal privately to paper/atlas_council_training.jsonl",
    });
    new CfnOutput(this, "ResearchFunction", { value: worker.functionName });
  }
}
