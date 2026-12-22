# The AWS CLI: install, configure, profiles & `aws login`

!!! abstract "Definition"
    The **AWS CLI** is a **command-line program that controls AWS services**: `aws <service> <operation> --options`.

    - **Credentials** say who you are. **Region** says where to act. **Profile** is a named set of both.
    - **Check who you are:** `aws sts get-caller-identity`.

??? quote "Official wording"
    "The AWS Command Line Interface (AWS CLI) is an open source tool that enables you to interact with AWS
    services using commands in your command-line shell." ([What is the AWS CLI?](https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-welcome.html))

Everything you click in the console is an API call, and the CLI makes the same calls from a terminal. That makes it scriptable
([shell scripts](../linux/shell-scripting.md)), repeatable and usable over [SSH](../tools/ssh.md) on a server with no browser.

```mermaid
flowchart LR
  C[Console] --> API{{AWS API<br/>HTTPS + signature}}
  CLI[AWS CLI] --> API
  SDK["SDK: boto3"] --> API
  TF[Terraform] --> API
  API --> I{IAM: allowed?}
  I -- yes --> S["EC2, S3, RDS, ..."]
  I -- no --> E[AccessDenied]
```

There's no secret back door. Whatever the console can do, a script can do too, with the same permissions. Use the console to **explore** and the CLI for anything you'll do **twice**.

## Install (version 2)
```bash
# Linux x86_64 (e.g. inside your Multipass VM or EC2)
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
sudo apt install -y unzip && unzip awscliv2.zip
sudo ./aws/install
aws --version
```
Linux on ARM uses `awscli-exe-linux-aarch64.zip`. macOS and Windows have installers. See [Install the AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
The [curl](../tools/curl.md) flags here are `-o`, which writes the download to a file.

## Give it credentials: three ways
**1. `aws login`** (newer CLI v2, recommended for people): "You can use your existing AWS Management Console sign-in credentials
for programmatic access to AWS services." It opens a browser flow "and this will automatically generate temporary credentials."
([Login for AWS local development](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html))
```bash
aws login            # asks for a Region if none is configured; needs a browser
```

**2. `aws configure`** with an IAM user's access key (long-term; useful where a browser callback can't work,
such as inside a VM):
```bash
aws configure
# AWS Access Key ID [None]: AKIA…
# AWS Secret Access Key [None]: ****
# Default region name [None]: ap-south-1
# Default output format [None]: json
```
> "The AWS CLI stores sensitive credential information that you specify with `aws configure` in a local file named
> `credentials`, in a folder named `.aws` in your home directory." ([Configuration and credential file settings](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-files.html))

```ini
# ~/.aws/credentials                     # ~/.aws/config
[default]                                [default]
aws_access_key_id = AKIA…                region = ap-south-1
aws_secret_access_key = …                output = json
```
Protect it: `chmod 600 ~/.aws/credentials`, and never copy `.aws/` into a repo or Docker image.

**3. Environment variables**: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_REGION`, `AWS_PROFILE`
(see [Environment variables](../linux/environment-variables.md)). On AWS compute, use an **IAM role**: the CLI and SDKs find role credentials automatically.

Precedence (simplified): command-line options → environment variables → `aws login`/SSO cache and the credentials/config files → role
credentials from the container or instance.

```mermaid
flowchart TD
  A["--profile or --region<br/>in the command?"] -- no --> B["Environment variables?<br/>AWS_ACCESS_KEY_ID"]
  B -- no --> C["Login or SSO session, or keys<br/>in ~/.aws for this profile?"]
  C -- no --> D["A role from the server<br/>or container?"]
  D -- no --> E["Unable to locate credentials"]
  A -- yes --> U[Use it]
  B -- yes --> U
  C -- yes --> U
  D -- yes --> U
```

**A real trap:** an old `AWS_ACCESS_KEY_ID` left in your shell quietly beats the profile you've just set up in `~/.aws`. When the wrong identity shows up, run `aws configure list`. Its last columns show where each value came from.

## Profiles: several identities side by side
```bash
aws configure --profile demo-admin
aws s3 ls --profile demo-admin
export AWS_PROFILE=demo-admin         # default for this shell
aws configure list                   # which values are in effect, and from where
aws sts get-caller-identity          # "who am I?": account ID and user/role ARN. Run this first when debugging
```

!!! tip "Before anything that deletes"
    Run `aws sts get-caller-identity`. It takes a second and tells you which account you're about to change. Many teams also show the profile name in their shell prompt and use separate accounts for testing and production.

## Command shape
```
aws <service> <operation> [--options]
aws ec2 describe-instances --region ap-south-1 --output table
aws s3 ls s3://my-bucket/prefix/
aws s3 cp file.txt s3://my-bucket/      # high-level s3 commands
aws s3api put-bucket-versioning …       # low-level, 1:1 with the S3 API
aws <service> help                      # built-in documentation
```
`--query` (JMESPath) filters output, `--output json|table|text|yaml` sets the format, `--dryrun` previews `aws s3` changes, and
`--debug` shows the raw HTTP requests ([HTTP](../web/http.md) again).

More commands: [AWS CLI command sheet](aws-cli-commands.md).

| Global option | Effect |
|---------------|--------|
| `--profile name` | use this identity |
| `--region ap-south-1` | act in this Region |
| `--output json` | also `yaml`, `yaml-stream`, `text`, `table` |
| `--query "…"` | filter the answer on your computer |
| `--no-cli-pager` | print directly, without opening a pager |
| `--no-paginate` | fetch only the first page of results |
| `--endpoint-url URL` | talk to another server, such as a local test copy |
| `--debug` | show everything |

### `--query` in three steps

The full answer is large JSON. Go down one level at a time:

```bash
# 1. The structure: a list of Reservations, each with a list of Instances
aws ec2 describe-instances --query "Reservations[].Instances[]"

# 2. Choose fields, and name them
aws ec2 describe-instances \
  --query "Reservations[].Instances[].{id:InstanceId, state:State.Name, ip:PublicIpAddress}" --output table

# 3. Filter on the server first: faster, less data
aws ec2 describe-instances --filters "Name=instance-state-name,Values=running" \
  --query "Reservations[].Instances[].InstanceId" --output text
```

`--filters` works at AWS, before sending. `--query` works on your computer, after everything has arrived.

### In scripts: wait, don't guess

Starting a server takes a varying amount of time. Instead of `sleep 60`, let the CLI wait for the state you need:

```bash
#!/usr/bin/env bash
set -euo pipefail
id="$1"

aws ec2 start-instances --instance-ids "$id" > /dev/null
aws ec2 wait instance-status-ok --instance-ids "$id"       # returns when it's ready
ip="$(aws ec2 describe-instances --instance-ids "$id" \
        --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)"
echo "ready: ssh ubuntu@$ip"
```

| Exit code | Meaning ([AWS docs](https://docs.aws.amazon.com/cli/latest/userguide/cli-usage-returncodes.html)) |
|:---------:|---------|
| 0 | success |
| 1 | one or more S3 transfers failed |
| 2 | the command couldn't be parsed; for S3, some files were skipped |
| 130 | you pressed Ctrl-C |
| 252 | invalid syntax or parameter |
| 253 | missing configuration or credentials |
| 254 | AWS received the request and returned an error, such as `AccessDenied` |
| 255 | the command failed for another reason |

## Troubleshooting

| Error | Likely cause |
|-------|--------------|
| `Unable to locate credentials` | not configured, or the wrong `AWS_PROFILE` |
| `You must specify a region` | `aws configure set region ap-south-1`, or `--region` |
| `AccessDenied` / `UnauthorizedOperation` | the identity's [IAM policy](iam.md) doesn't allow that action |
| `SignatureDoesNotMatch` / `RequestTimeTooSkewed` | wrong secret, or the **clock is out of sync** (sync the machine's time) |
| `aws login` callback fails inside a VM | no browser in the VM; use `aws configure` or a device or remote flow |

## Check yourself

??? question "The CLI works on your laptop, but the same command on EC2 says 'Unable to locate credentials'. What's the right fix?"
    Attach an IAM role to the instance. Copying your keys onto the server also works, but leaves long-term secrets on a machine that others may reach.

??? question "`aws s3 ls` works, but `aws ec2 describe-instances` returns an empty list although you have servers. Why?"
    Buckets are listed for the whole account, while instances belong to a Region. Your default Region is probably a different one, so add `--region`.

## Related
[IAM](iam.md) · [S3 CLI](s3.md#working-from-the-cli) · [EC2](ec2.md) · [curl](../tools/curl.md) · [Environment variables](../linux/environment-variables.md) · [Shell scripting](../linux/shell-scripting.md)

## Sources
- AWS CLI User Guide: [What is the AWS CLI?](https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-welcome.html) · [Install](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) · [Configuration and credential files](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-files.html) · [Login with console credentials](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html) · [Quickstart](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-quickstart.html)
