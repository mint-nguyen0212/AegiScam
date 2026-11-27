# AWS Hackathon Sandbox --- Technical Support Context

> **Purpose:** This document is a working technical-support handoff for
> Kiro IDE. Use it as project context when inspecting, testing, or
> troubleshooting the AWS Hackathon Sandbox.
>
> **Source of truth:** The organizer-provided *Technical Support FAQ*
> (Vietnamese/English, 7 pages), supplemented by test results explicitly
> recorded in this document. If a test result conflicts with the FAQ, do
> not silently override either: report the discrepancy and ask the
> organizers (BTC).

## 1. Environment overview

  -----------------------------------------------------------------------
  Item                                Value
  ----------------------------------- -----------------------------------
  AWS account ID                      `403567743630`

  IAM user                            `Hackathon-037`

  Allowed AWS Regions                 `us-east-1` (N. Virginia),
                                      `ap-southeast-1` (Singapore)

  Sandbox budget freeze threshold     USD 20

  Sandbox expiry                      15 December 2026

  Primary CLI environment             AWS CloudShell

  Kiro authentication                 AWS IAM Identity Center (separate
                                      from the AWS IAM user)
  -----------------------------------------------------------------------

**Security:** Never place passwords, session tokens, access keys, secret
keys, or other credentials in this file, source code, Kiro prompts, Git
commits, or support messages. Do not attempt to create access keys.

## 2. Authentication: two separate identities

The organizer FAQ explicitly distinguishes two credential sets. They are
not interchangeable.

### 2.1 Kiro --- AWS IAM Identity Center

-   Sign in to Kiro using the organization sign-in option (the option
    that asks for a Start URL).
-   Start URL: `https://d-9066641411.awsapps.com/start`
-   Region: `us-east-1`
-   Use the member email and password created when accepting the AWS
    invitation.
-   Update Kiro to the latest version if the organization sign-in option
    is missing.
-   The invitation's **Accept invitation** link is single-use. If it was
    already opened, do not keep reusing it; sign in directly at the
    Start URL and use **Forgot password** if needed.
-   The Kiro invitation and AWS Console IAM-user details are sent
    separately.
-   The KiroProfile/KiroCreditPool entries in the AWS access portal do
    not need to be opened to sign in to Kiro; launch Kiro and
    authenticate there.

### 2.2 AWS Console / CloudShell --- IAM user

-   IAM username format: `Hackathon-XXX` (this account uses
    `Hackathon-037`), not the member email.
-   Use the AWS Console sign-in link supplied by BTC, or select **IAM
    user** and enter the account ID.
-   Do not use Root user sign-in.
-   Passwords are case-sensitive; check for accidental whitespace when
    pasting.
-   If the IAM password is forgotten, ask BTC to reset it.

### 2.3 AWS CLI

-   Sandbox users are not allowed to create or receive IAM access keys.
-   Use AWS CloudShell from the AWS Console, in `us-east-1` or
    `ap-southeast-1`.
-   CloudShell includes AWS CLI and Git and uses the current console
    session credentials.
-   If `cloudshell:CreateEnvironment` is denied, first verify the
    selected Region is one of the two allowed Regions; if it still
    fails, send BTC the exact error and Region.

## 3. Region and organization policy

Only these Regions are allowed:

-   `us-east-1`
-   `ap-southeast-1`

Other Regions are blocked by an AWS Organizations Service Control Policy
(SCP). An error containing `explicit deny in a service control policy`
in another Region is expected under the documented policy.

**Important Bedrock exception:** The FAQ says Bedrock inference profiles
may route requests to another Region within the same geographic area and
that this routing is configured/allowed. Use the documented inference
profile IDs below; do not invent a different profile or manually target
an unapproved Region.

## 4. Services listed as available

The FAQ lists most common AWS services as available, subject to
permissions, service-specific limits, and SCPs.

  -----------------------------------------------------------------------
  Category                            Services listed in FAQ
  ----------------------------------- -----------------------------------
  AI / ML                             Bedrock, SageMaker, Amazon Q,
                                      Comprehend, Textract, Rekognition,
                                      Transcribe, Polly

  Compute / containers                EC2, Lambda, ECS/Fargate, ECR, EKS,
                                      App Runner

  Data / storage                      S3, DynamoDB, RDS, ElastiCache,
                                      OpenSearch, Redshift Serverless

  Integration / networking            API Gateway, CloudFront, SQS, SNS,
                                      EventBridge, Step Functions

  Security                            Cognito, Secrets Manager, KMS; IAM
                                      is restricted to pre-created BTC
                                      roles

  Management                          CloudFormation, CloudShell,
                                      CloudWatch, Systems Manager
  -----------------------------------------------------------------------

The FAQ names AWS Marketplace, Billing, and Cost Explorer as examples of
blocked services/features.

**Do not interpret "listed as available" as proof that every API/action
is allowed.** Permissions may differ between list/read, create/manage,
invoke/execute, and service-linked operations. A successful list call
proves only that specific API action worked.

## 5. Resource limits and prohibited operations

The following restrictions are documented by BTC:

  -----------------------------------------------------------------------
  Service / resource                  Limit
  ----------------------------------- -----------------------------------
  EC2                                 Instance families `t3`, `t3a`,
                                      `t4g` from nano through large, and
                                      `c7g.large`

  EBS                                 Maximum 100 GiB per volume; do not
                                      use `io1` or `io2`

  RDS                                 Only `db.t3` and `db.t4g`, micro
                                      through medium

  SageMaker                           Only `ml.t3`, `ml.m5.large`, and
                                      `ml.c5.large`

  Bedrock                             No Provisioned Throughput;
                                      fine-tuning is not supported
  -----------------------------------------------------------------------

Do not create these resources/services:

-   Kendra
-   FSx
-   WorkSpaces
-   GameLift
-   Global Accelerator
-   Redshift provisioned clusters (the FAQ separately lists Redshift
    Serverless as available)

The team must not:

-   Purchase Reserved Instances or Savings Plans.
-   Register domains.
-   Request Service Quota increases.
-   Create IAM users.
-   Create or modify IAM roles.
-   Create access keys.
-   Enable or disable AWS Regions.

**Cost safety:** The account freezes at USD 20. Billing and Cost
Explorer are blocked. Prefer serverless services where appropriate,
choose the smallest permitted resources, set CloudWatch log retention,
and stop/delete unused EC2, RDS, NAT Gateway, Load Balancer, and other
billable resources. Check for billable resources before ending a test.
Do not deploy or create resources just to "see whether it works" without
a clear need.

## 6. IAM roles pre-created by BTC

Teams cannot create or modify IAM roles. BTC pre-created these roles in
each Sandbox account:

  Role                            Intended attachment
  ------------------------------- ----------------------------------
  `hackathon-bedrock-lambda`      Lambda execution role
  `hackathon-bedrock-ec2`         EC2 instance profile
  `hackathon-bedrock-agentcore`   Amazon Bedrock AgentCore Runtime

Usage:

-   **Lambda:** When creating a function, select **Use an existing
    role** and choose `hackathon-bedrock-lambda`. Do not choose **Create
    a new role**.
-   **EC2:** In **Advanced details → IAM instance profile**, select
    `hackathon-bedrock-ec2`.
-   **AgentCore:** Use `hackathon-bedrock-agentcore`. The FAQ documents
    `bedrock-agentcore-starter-toolkit` in CloudShell (installed with
    `uv`) and `direct_code_deploy`. Container deployment through
    CodeBuild is not supported by the FAQ's instructions.
    Observability/X-Ray warnings during deployment may be ignored as
    stated in the FAQ.

Example from the FAQ (replace the account ID and agent name with the
correct values; do not expose credentials):

``` bash
agentcore configure \
  -e agent.py \
  -n <agent_name> \
  -er arn:aws:iam::<account_id>:role/hackathon-bedrock-agentcore \
  -dt direct_code_deploy \
  -rt PYTHON_3_12 \
  -dm \
  -r ap-southeast-1 \
  -ni

agentcore deploy
```

The FAQ says these three roles are permitted to: - Call Amazon Nova
models and Titan Embeddings. - Use Bedrock Guardrails. - Write
CloudWatch logs.

Each role is attachable only to its corresponding service. Do not assume
the Lambda/EC2/AgentCore roles are interchangeable, or that they grant
the IAM user direct model-invocation permission in CloudShell.

## 7. Amazon Bedrock --- documented configuration

### 7.1 Allowed model families and inference profiles

The FAQ says to use Amazon Nova models; third-party models that require
AWS Marketplace agreements (for example, Anthropic Claude) are not
available in this Sandbox.

Documented Nova Lite inference profiles:

  Calling Region     Inference profile ID
  ------------------ ------------------------------
  `ap-southeast-1`   `apac.amazon.nova-lite-v1:0`
  `us-east-1`        `us.amazon.nova-lite-v1:0`

The FAQ says inference profiles can route requests to another Region
within the same geographic area and that this routing is enabled in the
current configuration.

Do not use Provisioned Throughput or attempt model fine-tuning.

### 7.2 First-invocation account verification

The FAQ explicitly documents this first-use error:

``` text
AccessDeniedException:
Your account is currently being verified.
Verification normally takes less than 2 hours.
Until your account is verified, you may not have access to this operation.
```

Interpretation per BTC FAQ: - This is AWS account verification for
first-time Bedrock use. - It is not, by itself, evidence of a missing
IAM permission or an organizer policy block. - Wait a few minutes
(normally under 2 hours) and retry. - If it continues after more than 2
hours, the FAQ says to contact `aws-verification@amazon.com`.

When reporting the issue, include the exact error, Region,
model/inference profile ID, time, and request ID if available.

### 7.3 Commands used for metadata and inference checks

List Amazon foundation models:

``` bash
aws bedrock list-foundation-models \
  --region us-east-1 \
  --by-provider Amazon
```

Inspect the US Nova Lite inference profile:

``` bash
aws bedrock get-inference-profile \
  --inference-profile-identifier us.amazon.nova-lite-v1:0 \
  --region us-east-1
```

Inspect the APAC Nova Lite inference profile:

``` bash
aws bedrock get-inference-profile \
  --inference-profile-identifier apac.amazon.nova-lite-v1:0 \
  --region ap-southeast-1
```

Minimal Nova Lite Converse smoke test (may incur small model-inference
charges):

``` bash
aws bedrock-runtime converse \
  --model-id apac.amazon.nova-lite-v1:0 \
  --region ap-southeast-1 \
  --messages '[{"role":"user","content":[{"text":"Reply with exactly: AWS Bedrock works"}]}]' \
  --inference-config '{"maxTokens":50,"temperature":0}'
```

### 7.4 Current Bedrock test results for this account

These are observed results from the current support session, not general
assumptions:

  ---------------------------------------------------------------------------------------------------------------------------------
  Test                                                                           Observed result            What it establishes
  ------------------------------------------------------------------------------ -------------------------- -----------------------
  `aws sts get-caller-identity`                                                  Success; IAM user          Current CloudShell
                                                                                 `Hackathon-037`, account   identity
                                                                                 `403567743630`             

  `aws bedrock list-foundation-models --region us-east-1 --by-provider Amazon`   Success; Amazon model      List-models permission
                                                                                 metadata returned          works

  `get-inference-profile` for `us.amazon.nova-lite-v1:0` in `us-east-1`          Success; profile `ACTIVE`, Profile metadata is
                                                                                 type `SYSTEM_DEFINED`      accessible

  `get-inference-profile` for `apac.amazon.nova-lite-v1:0` in `ap-southeast-1`   Success; profile `ACTIVE`  Profile metadata is
                                                                                                            accessible

  `aws bedrock-runtime converse` using `apac.amazon.nova-lite-v1:0` in           `AccessDeniedException`:   Inference not yet
  `ap-southeast-1`                                                               account currently being    confirmed; matches the
                                                                                 verified                   FAQ's documented
                                                                                                            first-use verification
                                                                                                            case
  ---------------------------------------------------------------------------------------------------------------------------------

The US profile metadata returned three model ARNs in `us-east-1`,
`us-west-2`, and `us-east-2`. Do not infer that those Regions can be
selected directly by the user. Follow the FAQ's approved
inference-profile usage and organization routing policy.

**Current status:** Bedrock metadata access is confirmed. Actual Nova
inference is pending AWS account verification. Retry after the
documented waiting period; do not mark Bedrock invocation as permanently
denied based on this error alone.

## 8. SageMaker --- observed tests and interpretation

Observed in `us-east-1`:

-   `aws sagemaker list-domains` returned an empty `Domains` list.
-   `list-training-jobs`, `list-notebook-instances`, `list-models`,
    `list-endpoints`, `list-algorithms`, and
    `list-hyper-parameter-tuning-jobs` succeeded and returned empty
    lists.
-   `aws iam list-roles` filtered for trust policies containing
    `sagemaker.amazonaws.com` returned no roles.
-   `aws datazone list-domains --region us-east-1` failed with an
    explicit deny from an AWS Organizations SCP.
-   SageMaker Console displayed an error associated with SageMaker
    Unified Studio / DataZone.

Interpretation: - Empty lists mean no matching resources were returned;
they do **not** prove that the service is disabled. - The DataZone
`ListDomains` denial proves that this DataZone API action is blocked by
an SCP. It does not prove every SageMaker API is blocked. - No role
found in the role-list output with a SageMaker service trust policy does
not prove all SageMaker functionality is unavailable. - The FAQ lists
SageMaker as an available service but limits instance types to `ml.t3`,
`ml.m5.large`, and `ml.c5.large`. - Do not create a SageMaker domain,
notebook, training job, endpoint, or other billable resource merely to
test availability. First test non-mutating APIs and confirm with BTC if
a required execution path needs a role that is not present.

## 9. Interpreting AWS errors correctly

Use these distinctions when diagnosing failures:

  ---------------------------------------------------------------------------------
  Observation / error                           Safe interpretation
  --------------------------------------------- -----------------------------------
  `AccessDeniedException` with "account is      Follow BTC's Bedrock verification
  currently being verified" on first Bedrock    guidance; retry after waiting
  invocation                                    

  `explicit deny in a service control policy`   Expected SCP restriction; switch to
  in a non-approved Region                      an approved Region

  DataZone `ListDomains` explicit SCP deny      That DataZone action is blocked; do
                                                not generalize to all SageMaker
                                                APIs

  IAM Dashboard errors such as                  Expected Sandbox restriction; IAM
  `iam:GetAccountSummary` or                    Dashboard is not available to the
  `iam:ListAccessKeys`                          team

  `uxc:GetAccountCustomizations`                Console customization call; FAQ
                                                says it can be ignored

  Empty list response                           API call succeeded but no resources
                                                were returned; not proof that
                                                create/invoke is allowed

  `AccessDenied` on a service action not        Capture exact action, service,
  covered by the FAQ                            Region, identity, and request ID;
                                                ask BTC rather than guessing
  ---------------------------------------------------------------------------------

For every test, record: 1. Exact command or console action. 2. AWS
identity used (IAM user or an attached BTC role). 3. Service and API
action. 4. Region. 5. Exact error text and request ID. 6. Timestamp and
whether the action is read/list, create/manage, or invoke/execute. 7.
Whether the operation could create billable resources.

## 10. Support escalation checklist

When contacting BTC, include:

-   Team name and team ID.
-   Relevant account identity: Kiro member email **or** AWS IAM username
    `Hackathon-XXX`.
-   AWS service, Region, and model ID (if applicable).
-   Exact error message as text.
-   Screenshot and the steps immediately preceding the error.
-   Request ID and timestamp, if available.

Never send passwords by email.

For the Bedrock account-verification message specifically, BTC FAQ
directs users to wait (normally under 2 hours), retry, and if it
persists beyond 2 hours contact `aws-verification@amazon.com`.

## 11. Recommended safe workflow for Kiro

When asked to test or troubleshoot this Sandbox:

1.  **Read this document first.** Treat the BTC FAQ constraints as hard
    operating boundaries.

2.  **Confirm identity and Region** before interpreting permissions:

    ``` bash
    aws sts get-caller-identity
    aws configure get region
    ```

    If no default Region is configured, pass `--region` explicitly on
    every command.

3.  **Prefer read-only/list/describe calls first.** Do not create
    infrastructure just to probe permissions.

4.  **Separate permission layers:** distinguish list/read from
    create/manage and invoke/execute. Also distinguish IAM policy denial
    from SCP denial and AWS account verification.

5.  **Use only approved Regions** and the documented Bedrock inference
    profiles.

6.  **Use the correct pre-created role** only on its intended service.
    Never try to create or edit roles.

7.  **Before any mutating or billable action,** explain what will be
    created, the permitted instance/size, likely cost drivers, cleanup
    steps, and obtain explicit user approval.

8.  **After a test,** stop/delete temporary billable resources if
    appropriate and verify cleanup.

9.  **Do not claim a service is fully available or unavailable** based
    on one list API. State exactly which operation was tested and its
    result.

10. **If the FAQ does not answer the issue,** preserve the raw error and
    escalate to BTC rather than inventing a workaround that violates the
    Sandbox policy.

## 12. Suggested service test matrix

Use this as a tracking template. Fill only with observed results; do not
pre-mark services as working based solely on the FAQ's availability
list.

  ------------------------------------------------------------------------------------------
  Category     Service          Read/list    Create/manage   Invoke/execute   Notes
                                test         test            test             
  ------------ ---------------- ------------ --------------- ---------------- --------------
  AI/ML        Bedrock          Partially    Not tested      Pending account  See Section 7
                                confirmed                    verification     

  AI/ML        SageMaker        Several list Not tested      Not tested       See Section 8
                                APIs                                          
                                succeeded;                                    
                                empty                                         
                                results                                       

  AI/ML        Comprehend       Not tested   Not tested      Not tested       

  AI/ML        Textract         Not tested   Not tested      Not tested       

  AI/ML        Rekognition      Not tested   Not tested      Not tested       

  AI/ML        Transcribe       Not tested   Not tested      Not tested       

  AI/ML        Polly            Not tested   Not tested      Not tested       

  Compute      Lambda           Not tested   Not tested      Not tested       Pre-created
                                                                              Lambda role
                                                                              exists

  Compute      EC2              Not tested   Not tested      Not tested       Strict
                                                                              instance/EBS
                                                                              limits

  Containers   ECS/Fargate      Not tested   Not tested      Not tested       

  Containers   ECR              Not tested   Not tested      Not tested       

  Containers   EKS              Not tested   Not tested      Not tested       

  Compute      App Runner       Not tested   Not tested      Not tested       

  Storage      S3               Not tested   Not tested      Not tested       

  Database     DynamoDB         Not tested   Not tested      Not tested       

  Database     RDS              Not tested   Not tested      Not tested       Strict
                                                                              instance
                                                                              limits

  Database     ElastiCache      Not tested   Not tested      Not tested       

  Search       OpenSearch       Not tested   Not tested      Not tested       

  Data         Redshift         Not tested   Not tested      Not tested       Redshift
               Serverless                                                     provisioned
                                                                              clusters
                                                                              prohibited

  Networking   API Gateway      Not tested   Not tested      Not tested       

  CDN          CloudFront       Not tested   Not tested      Not tested       

  Messaging    SQS              Not tested   Not tested      Not tested       

  Messaging    SNS              Not tested   Not tested      Not tested       

  Events       EventBridge      Not tested   Not tested      Not tested       

  Workflow     Step Functions   Not tested   Not tested      Not tested       

  Identity     Cognito          Not tested   Not tested      Not tested       

  Security     Secrets Manager  Not tested   Not tested      Not tested       

  Security     KMS              Not tested   Not tested      Not tested       

  Monitoring   CloudWatch       Not tested   Not tested      Not tested       Role logging
                                                                              permission
                                                                              documented

  IaC          CloudFormation   Not tested   Not tested      Not tested       

  Management   Systems Manager  Not tested   Not tested      Not tested       
  ------------------------------------------------------------------------------------------

------------------------------------------------------------------------

## 13. Primary source and precedence

Primary source: BTC *Technical Support FAQ*, Vietnamese/English, 7
pages, provided by the user.

Relevant FAQ sections: - Pages 1--3: account credentials, IAM Identity
Center, Kiro sign-in. - Pages 3--5: Regions, service availability,
resource limits, IAM roles, CloudShell, Bedrock. - Page 5: budget,
expiry, cost-saving guidance, and support escalation.

This handoff also records live observations from the current AWS Sandbox
troubleshooting session. Marked observations are not additional BTC
policy. If uncertain whether an action is permitted, do not proceed with
a mutating or billable operation; ask the user or BTC first.
