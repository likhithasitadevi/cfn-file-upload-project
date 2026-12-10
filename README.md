# Cloud File Upload and Notification System (AWS CloudFormation)

A file upload web app deployed entirely with AWS CloudFormation. Users upload files through a Flask app on EC2. Files are stored in a private S3 bucket, and S3 triggers an SNS email notification.

- **Region:** us-east-1 (N. Virginia)
- **Stack name:** `cfn-file-upload-project`
- **Stack:** Flask + Boto3, Gunicorn, Nginx, systemd on Amazon Linux 2023

## Architecture

1. User opens the app at the EC2 public IP.
2. User selects and uploads a file.
3. Flask receives the file.
4. Boto3 stores it in the private S3 bucket under `uploads/`.
5. S3 raises an `s3:ObjectCreated:*` event.
6. The event is published to an SNS topic.
7. SNS emails the confirmed subscriber.

## Resources created

VPC, public subnet, internet gateway, gateway attachment, route table, internet route, subnet route association, security group, IAM role, instance profile, EC2 instance, S3 bucket, SNS topic, SNS topic policy, SNS email subscription.

## Repository structure

| Path | Contents |
| --- | --- |
| `templates/` | CloudFormation templates (v1 initial, v2 after change request CR001) |
| `app/` | Application files that the template writes onto EC2 through User Data |
| `lambda/` | Lambda function added in v2 through a change set |
| `screenshots/` | Evidence of each step |

The files in `app/` are copies of the code embedded in the `UserData` section of `file-upload-v1.yaml`. The template is what actually deploys them.

## Parameters

| Parameter | Description |
| --- | --- |
| BucketName | Globally unique S3 bucket name |
| NotificationEmail | Address that receives SNS notifications |
| AllowedHttpCIDR | `<your-public-ip>/32`, the only source allowed on port 80 |
| InstanceType, AmiId, VpcCIDR, SubnetCIDR, Environment | Defaults provided |

## Deployment

1. Open CloudFormation in us-east-1 and choose **Create stack**.
2. Upload `templates/file-upload-v1.yaml`.
3. Enter the stack name `cfn-file-upload-project` and the parameters above.
4. Acknowledge the IAM capability and submit.
5. Confirm the SNS subscription from the email you receive.
6. Open `ApplicationURL` from the stack **Outputs** tab and upload a test file.

## Security notes

- The S3 bucket blocks all public access and uses SSE-S3 encryption.
- The EC2 role can only run `s3:PutObject` on `uploads/*`. There are no access keys in the code.
- Inbound HTTP is limited to one IP address, and SSH is not enabled.
- IMDSv2 is required and the EBS volume is encrypted.
- The app uses HTTP only, so use dummy files for testing.

## Change set CR001 (v2)

*Describe the change set `file-upload-changeset-v2`: Testing tags, S3 versioning enabled, Owner tag `DevOps`, SNS display name `FileUploadTesting`.*

## Drift detection (INC001)

*Describe the manual changes made and the drift results.*

## Lambda integration

Template `file-upload-v2.yaml` adds a Lambda function (`NotificationFormatter`, Python 3.13) between S3 and SNS:

- S3 now sends `s3:ObjectCreated:*` events for the `uploads/` prefix to the Lambda function instead of directly to SNS.
- The function formats a plain-text message (file name, bucket, size, region, upload time, object key) and publishes it to the existing SNS topic, so the email subscription is kept.
- New resources: `NotificationFormatterRole` (basic Lambda logging plus `sns:Publish` on the project topic only), `NotificationFormatter`, and `AllowS3InvokeFormatter` (lets only this bucket in this account invoke the function).
- The old S3-to-SNS statement was removed from the topic policy.
- The function source is also in `lambda/lambda_function.py` (it is embedded inline in the template with `ZipFile`).

## Screenshots

| Step | Screenshot |
| --- | --- |
| Stack created | ![](screenshots/01-stack-create-complete.png) |
| Outputs | ![](screenshots/02-outputs.png) |
| Upload success | ![](screenshots/03-app-upload-success.png) |
| SNS email | ![](screenshots/04-sns-email.png) |
| S3 uploads | ![](screenshots/05-s3-bucket-uploads.png) |
| Change set | ![](screenshots/06-change-set.png) |
| Versioning enabled | ![](screenshots/07-versioning-enabled.png) |
| Drift detected | ![](screenshots/08-drift-detected.png) |
| Drift details | ![](screenshots/09-drift-details.png) |

## Cleanup

Empty the S3 bucket first (delete all versions if versioning is on), then delete the stack `cfn-file-upload-project`.
