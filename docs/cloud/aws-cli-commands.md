# AWS CLI command sheet

!!! abstract "Definition"
    This is a **copy-and-adapt list of the AWS commands used most often**, grouped by service. Each one follows `aws <service> <operation> --options`.

These commands go with the pages [AWS CLI](aws-cli.md), [EC2](ec2.md), [S3](s3.md) and [RDS](rds.md).
Placeholders look like `<this>`. Every command assumes `aws configure` or `aws login` has been done.

```mermaid
flowchart LR
  A["Who am I?<br/>sts get-caller-identity"] --> B["What exists?<br/>describe- or ls"] --> C["Preview<br/>--dryrun or --dry-run"] --> D["Change it"] --> E["Check<br/>describe- again"]
```

Follow this order whenever a command changes something. `aws s3` uses `--dryrun`, while `aws ec2` uses `--dry-run`, which only checks your *permissions* and reports `DryRunOperation` as its "error" if you'd be allowed.

## Identity and configuration
```bash
aws --version
aws configure                      # access key, secret, default region, output format
aws configure list                 # show what is in effect and where each value comes from
aws login                          # browser sign-in, temporary credentials (newer CLI v2)
aws sts get-caller-identity        # "who am I?": account, user/role ARN
aws configure --profile demo-admin  # a second named profile
aws s3 ls --profile demo-admin      # use it for one command
export AWS_PROFILE=demo-admin       # ...or for the whole shell session
```

## EC2
```bash
aws ec2 describe-instances --query "Reservations[].Instances[].[InstanceId,State.Name,PublicIpAddress]" --output table
aws ec2 stop-instances      --instance-ids <i-0123456789abcdef0>
aws ec2 start-instances     --instance-ids <i-0123456789abcdef0>
aws ec2 terminate-instances --instance-ids <i-0123456789abcdef0>   # permanent

chmod 400 demo-lab-key.pem                                  # ssh refuses keys others can read
ssh -i demo-lab-key.pem ubuntu@<public-ip-or-dns>           # Ubuntu AMI user is "ubuntu"
scp -i demo-lab-key.pem app.py ubuntu@<public-ip>:/home/ubuntu/
```

```bash
# My public IP, and an SSH rule for only that address
MYIP="$(curl -s https://checkip.amazonaws.com)"
aws ec2 authorize-security-group-ingress --group-id <sg-id> --protocol tcp --port 22 --cidr "$MYIP/32"
aws ec2 describe-security-groups --group-ids <sg-id> --query "SecurityGroups[0].IpPermissions"
aws ec2 revoke-security-group-ingress --group-id <sg-id> --protocol tcp --port 22 --cidr "<old-ip>/32"

# Wait for a state instead of guessing with sleep
aws ec2 wait instance-status-ok --instance-ids <i-0123456789abcdef0>

# Console output, when a server won't start or SSH doesn't answer
aws ec2 get-console-output --instance-id <i-0123456789abcdef0> --latest --output text
```

## S3
```bash
aws s3 mb s3://<globally-unique-bucket-name>
aws s3 ls                                        # buckets
aws s3 ls s3://<bucket>/posters/2027/            # objects under a prefix (note the trailing /)
aws s3 cp poster.jpg s3://<bucket>/posters/                  # upload
aws s3 cp s3://<bucket>/posters/poster.jpg .                 # download
aws s3 mv s3://<bucket>/a.txt s3://<bucket>/archive/a.txt    # move = copy + delete
aws s3 sync ./test-folder s3://<bucket>/test-folder/         # upload only what changed
aws s3 sync ./test-folder s3://<bucket>/test-folder/ --delete --dryrun   # preview deletions
aws s3 rm s3://<bucket>/posters/ --recursive
aws s3 presign s3://<bucket>/ticket-pdfs/9001.pdf --expires-in 3600      # temporary share link

aws s3api put-bucket-versioning --bucket <bucket> --versioning-configuration Status=Enabled
aws s3api put-bucket-lifecycle-configuration --bucket <bucket> --lifecycle-configuration file://lifecycle.json
aws s3api get-bucket-lifecycle-configuration --bucket <bucket>
```

## RDS
```bash
aws rds describe-db-instances --query "DBInstances[].[DBInstanceIdentifier,DBInstanceStatus,Endpoint.Address,Endpoint.Port]" --output table
curl -o global-bundle.pem https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem
psql "host=<endpoint> port=5432 dbname=postgres user=postgres sslmode=verify-full sslrootcert=global-bundle.pem"
aws rds stop-db-instance --db-instance-identifier <id>    # stops for up to 7 days, then auto-starts
```

## IAM

```bash
aws iam list-users --query "Users[].UserName" --output table
aws iam list-attached-user-policies --user-name <name>
aws iam list-groups-for-user --user-name <name>
aws iam list-access-keys --user-name <name>                       # how old are they?
aws iam get-access-key-last-used --access-key-id <AKIA...>
aws iam update-access-key --user-name <name> --access-key-id <AKIA...> --status Inactive   # leaked? do this first
aws iam simulate-principal-policy --policy-source-arn <user-or-role-arn> \
  --action-names s3:GetObject --resource-arns "arn:aws:s3:::<bucket>/*"    # would this be allowed?
```

## Logs

```bash
aws logs describe-log-groups --query "logGroups[].logGroupName" --output table
aws logs tail <log-group> --since 1h --follow          # like tail -f, for CloudWatch
aws logs tail <log-group> --since 1d --filter-pattern ERROR
aws cloudtrail lookup-events --max-results 10          # who did what, recently?
```

## Find things you forgot

```bash
# Running servers in every Region
for r in $(aws ec2 describe-regions --query "Regions[].RegionName" --output text); do
  aws ec2 describe-instances --region "$r" --filters Name=instance-state-name,Values=running \
    --query "Reservations[].Instances[].[InstanceId,InstanceType]" --output text | sed "s/^/$r /"
done

# In the current Region: disks attached to nothing, and addresses not in use
aws ec2 describe-volumes --filters Name=status,Values=available --query "Volumes[].[VolumeId,Size]" --output table
aws ec2 describe-addresses --query "Addresses[?AssociationId==null].[PublicIp,AllocationId]" --output table
```

## Cost hygiene
```bash
aws ce get-cost-and-usage --time-period Start=2026-12-01,End=2026-12-31 --granularity MONTHLY --metrics UnblendedCost
```
