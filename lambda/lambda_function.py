import os
import re
from datetime import datetime
from urllib.parse import unquote_plus
import boto3

sns = boto3.client('sns')

def handler(event, context):
    sent = 0
    for record in event.get('Records', []):
        if record.get('eventSource') != 'aws:s3':
            continue
        if not record.get('eventName', '').startswith('ObjectCreated:'):
            continue
        bucket = record['s3']['bucket']['name']
        obj = record['s3']['object']
        key = unquote_plus(obj['key'])
        if not key.startswith('uploads/'):
            continue
        filename = re.sub(r'^[0-9a-f]{32}-', '', key.rsplit('/', 1)[-1])
        size = obj['size']
        timestamp = datetime.fromisoformat(record['eventTime'].replace('Z', '+00:00'))
        message = '\n'.join([
            'Hello,', '',
            'Your file has been uploaded successfully to Amazon S3.', '',
            'Upload details:',
            f'File name: {filename}',
            f'Bucket name: {bucket}',
            f'File size: {size / 1048576:.2f} MiB ({size:,} bytes)',
            f'Region: {record["awsRegion"]}',
            f'Upload time (UTC): {timestamp:%Y-%m-%d %H:%M:%S}',
            f'Object key: {key}',
            'Status: Successfully uploaded', '',
            'Thank you,', 'Cloud File Upload Application',
            'AWS CloudFormation Project'
        ])
        sns.publish(TopicArn=os.environ['TOPIC_ARN'],
                    Subject='File Upload Successful', Message=message)
        sent += 1
    return {'notificationsPublished': sent}
