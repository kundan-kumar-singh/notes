# IAM: users, groups, roles, policies, RBAC & MFA

!!! abstract "Definition"
    **IAM** (Identity and Access Management) is the AWS service that decides **who may do what on which resource**.

    - **User:** a long-term identity. **Group:** a set of users. **Role:** an identity that's borrowed temporarily. **Policy:** a JSON document of permissions.
    - **The rule:** everything is denied unless a policy allows it, and an explicit **Deny always wins**.

??? quote "Official wording"
    "AWS Identity and Access Management (IAM) is a web service that helps you securely control access to
    AWS resources." ([What is IAM?](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html))

??? quote "Official wording: Policy"
    "A policy is an object in AWS that, when associated with an identity or resource, defines their
    permissions." "Most policies are stored in AWS as JSON documents." ([Policies and permissions in IAM](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies.html))

IAM answers two questions on every request. **Who are you?** That is [authentication](../design/authentication-authorization.md).
**Are you allowed to do this action on this resource?** That is authorization. Every console click and every CLI or SDK call is an
API request that IAM evaluates.

!!! tip "In plain words"
    A user is a person with a badge. A group is a department that shares the same access. A role is a hi-vis vest hanging by the door: whoever is allowed to put it on gets its access for a while, then hangs it back up. A policy is the list of doors.

```mermaid
flowchart LR
  A[Asha: user] --> G["developers: group"]
  B[Ben: user] --> G
  G --- P1["policy:<br/>read logs, deploy"]
  E[EC2 instance] -- assumes --> R["app-role: role"]
  R --- P2["policy:<br/>read one S3 bucket"]
```

## Identities

| Identity | AWS definition | Credentials | Use for |
|----------|----------------|-------------|---------|
| **Root user** | the account's original sign-in with "complete access to all AWS services and resources" | email + password (+MFA) | account-level tasks only |
| **IAM user** | "an entity that you create in your AWS account", "associated with one and only one AWS account" | password (console) and/or **access keys** (CLI) | people (small setups) or legacy tools |
| **IAM user group** | "a collection of IAM users" | none (not an identity you sign in as) | attach permissions once for a whole team |
| **IAM role** | "an IAM identity… that has specific permissions", "intended to be assumable by anyone who needs it" | **temporary** credentials | EC2/Lambda accessing S3, cross-account access, federated users |

Users and roles are like [Linux users](../linux/users-groups.md), groups are like Linux groups, and the root user is like Linux `root`.

## Policies: the JSON
```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Sid": "ListOneBucket", "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::demo-concert-media" },
    { "Sid": "ReadObjectsInIt", "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::demo-concert-media/*" }
  ]
}
```
([`examples/aws/readonly-s3-bucket-policy.json`](../examples.md#readonly-s3-bucket-policy))

| Element | Meaning |
|---------|---------|
| `Version` | the policy language version; always `"2012-10-17"` |
| `Sid` | an optional name for the statement |
| `Effect` | `Allow` or `Deny` |
| `Principal` | **who**; only in resource-based and trust policies |
| `Action` | `service:Operation`, wildcards allowed (`s3:Get*`) |
| `Resource` | an **ARN** (Amazon Resource Name): `arn:aws:service:region:account-id:resource` |
| `Condition` | optional, e.g. only from an IP range, only with MFA |
| `NotAction`, `NotResource`, `NotPrincipal` | "everything except"; easy to get wrong, so avoid them |

**Evaluation logic (simplified):** everything is **denied by default** → an explicit `Allow` grants access → an explicit
`Deny` anywhere **always wins**.

Types: **AWS managed** policies (`AdministratorAccess`, `ReadOnlyAccess`, `AmazonS3ReadOnlyAccess`, …; there are hundreds, so look them
up rather than memorise them), **customer managed** (your own, reusable) and **inline** (embedded in one identity). **Resource-based**
policies, such as S3 bucket policies, are attached to the resource instead of the identity.

```mermaid
flowchart TD
  R["Request: s3:GetObject on report.pdf"] --> D{Does any policy<br/>explicitly DENY it?}
  D -- yes --> X[Denied]
  D -- no --> A{Does any policy<br/>explicitly ALLOW it?}
  A -- no --> X2["Denied<br/>(the default)"]
  A -- yes --> L{Within the limits set by the<br/>organisation or a boundary?}
  L -- no --> X3[Denied]
  L -- yes --> OK[Allowed]
```

### Every kind of policy

| Policy type | Attached to | Grants access? | Purpose |
|-------------|-------------|:--------------:|---------|
| **Identity-based** | user, group, role | yes | what this identity may do |
| **Resource-based** | bucket, queue, key, … | yes | who may use this resource, even from other accounts |
| **Role trust policy** | role | yes, to assume it | who may become this role |
| **Permissions boundary** | user, role | no, sets a **maximum** | let teams create roles safely |
| **Service control policy (SCP)** | AWS account or group of accounts | no, sets a maximum | company-wide limits on identities |
| **Resource control policy (RCP)** | AWS account or group of accounts | no, sets a maximum | company-wide limits on resources |
| **Session policy** | one temporary session | no, sets a maximum | narrow a role for one use |
| **VPC endpoint policy** | VPC endpoint | no, sets a maximum | what may pass through this endpoint |
| **Access control list (ACL)** | S3 objects and a few others | yes | the old way; avoid it |

An identity can act only if a policy **allows** it, no maximum **excludes** it, and nothing **denies** it.

### Reading a policy: bucket or objects?

The example above needs **two** statements, and mixing them up is the most common S3 policy mistake. `ListBucket` acts on the *bucket* (`arn:aws:s3:::demo-concert-media`). `GetObject` acts on the *things inside* (`…/*`). If listing works and downloading doesn't, check for the missing `/*`.

A `Condition` narrows it further. This denies deletion unless the person has used MFA:

```json
{
  "Sid": "NoDeleteWithoutMFA",
  "Effect": "Deny",
  "Action": "s3:DeleteObject",
  "Resource": "arn:aws:s3:::demo-concert-media/*",
  "Condition": { "BoolIfExists": { "aws:MultiFactorAuthPresent": "false" } }
}
```

## RBAC and least privilege
> **RBAC (NIST).** "Access control based on user roles (i.e., a collection of access authorizations that a user receives
> based on an explicit or implicit assumption of a given role)." ([NIST CSRC glossary](https://csrc.nist.gov/glossary/term/role_based_access_control))
> AWS: "The traditional authorization model used in IAM is called role-based access control (RBAC)."

> **Least privilege (NIST).** "The principle that a security architecture is designed so that each entity is granted the
> minimum system resources and authorizations that the entity needs to perform its function." ([NIST CSRC glossary](https://csrc.nist.gov/glossary/term/least_privilege))

In practice, create groups per job function (`developers`, `junior-developers`, `billing`), attach policies to the
**groups**, and put users into groups. Start broad with managed policies while learning, then narrow them down. IAM Access Analyzer can
generate a policy from actual usage.

**Getting to least privilege step by step.** Nobody writes the perfect policy first time:

1. Start with *no* access and run the task.
2. Read the `AccessDenied` message, which names the exact action that's missing.
3. Allow that action, on that resource only.
4. Repeat until the task works. After a few weeks, use Access Analyzer to remove what was never used.

Watch out for permissions that lead to more permissions. Someone who can use `iam:AttachUserPolicy`, or `iam:PassRole` on any role, can usually make themselves an administrator.

## MFA and access keys
- **MFA** (multi-factor authentication): something you know (password) plus something you have (an authenticator app code, a passkey
  or a hardware key). AWS: "we recommend that you configure multi-factor authentication (MFA) to help protect your AWS
  resources." Enable it for **root** and every human user.
- **Access keys** ("long-term credentials for an IAM user or the AWS account root user") = Access Key ID (`AKIA…`) +
  Secret Access Key. The CLI and SDKs use them. Treat them like passwords: never commit them to Git or paste them in chat, rotate them,
  and delete unused ones. Prefer **temporary** credentials: `aws login`, IAM Identity Center, or **roles** for code running on AWS
  (an EC2 instance profile means no keys on the server at all).

### How a role works

```mermaid
sequenceDiagram
  participant A as Your app on EC2
  participant M as Instance metadata
  participant T as AWS STS
  participant S as S3
  Note over T,M: AWS gets temporary keys for app-role
  T-->>M: keys that expire in a few hours
  A->>M: SDK asks for credentials
  M-->>A: temporary keys
  A->>S: GetObject, signed with them
  S-->>A: the file
  Note over A,M: the SDK renews them before they expire
```

A role has **two** policies. The **permissions policy** says what it can do. The **trust policy** says *who may use it*:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "ec2.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
```

```mermaid
flowchart TD
  A{Who needs access?} -- "a person" --> P["IAM Identity Center<br/>or a user with MFA"]
  A -- "code on AWS" --> R["A role: no stored keys"]
  A -- "GitHub Actions, another cloud" --> O["A role through OIDC:<br/>no stored keys"]
  A -- "an old tool with no other way" --> K["An access key: few permissions,<br/>rotated regularly"]
```

### If a key leaks

1. **Deactivate** the key in IAM (you can turn it back on if you've picked the wrong one), then delete it.
2. Look in **CloudTrail** for what that key has done.
3. Check every Region for servers, users and roles you didn't create.
4. Contact AWS Support if there are charges you didn't cause.

## AWS's top best practices (from the IAM user guide)
Require MFA · use temporary credentials (federation for humans, roles for workloads) · protect the root user · apply
least-privilege permissions · regularly remove unused users, roles, permissions and credentials · use policy conditions.

## Check yourself

??? question "A user is in a group with `AdministratorAccess`. Another policy denies `s3:*`. Can they list buckets?"
    No. An explicit Deny beats any number of Allows.

??? question "What's the difference between a group and a role?"
    A group is a way to give the same permissions to several *users*, who keep their own logins. A role is an identity that's *taken on temporarily*, by people, services or other accounts, and has no password of its own.

??? question "Your policy allows `s3:GetObject` on `arn:aws:s3:::my-bucket`. Downloads fail. Why?"
    The resource names the bucket and not the objects in it. Use `arn:aws:s3:::my-bucket/*`.

## Related
[AWS account & root](aws-account-billing.md) · [AWS CLI](aws-cli.md) · [Linux users & groups](../linux/users-groups.md) · [Permissions](../linux/permissions.md) · [Authentication vs authorization](../design/authentication-authorization.md) · [S3](s3.md)

## Sources
- AWS IAM User Guide: [What is IAM?](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html) · [IAM users](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_users.html) · [User groups](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_groups.html) · [Roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html) · [Policies](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies.html) · [MFA](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_mfa.html) · [Access keys](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_access-keys.html) · [ABAC vs RBAC](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction_attribute-based-access-control.html) · [Best practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- NIST CSRC glossary: [RBAC](https://csrc.nist.gov/glossary/term/role_based_access_control) · [Least privilege](https://csrc.nist.gov/glossary/term/least_privilege)
