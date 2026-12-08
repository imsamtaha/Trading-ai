import { App } from "aws-cdk-lib";
import { AtlasCouncilTrainingStack } from "../lib/atlas-council-stack";

const app = new App();
new AtlasCouncilTrainingStack(app, "AtlasCouncilResearchSessions", {
  description: "Private ATLAS PAPER-only Council challenger research sessions (never broker orders)",
  env: {
    account: process.env.CDK_DEFAULT_ACCOUNT,
    region: process.env.CDK_DEFAULT_REGION,
  },
});
