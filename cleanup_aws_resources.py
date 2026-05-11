import boto3
import os

# AWS Configuration
AWS_REGION = 'us-east-1'  # Change to your region
S3_BUCKET_NAME = 'bridgethegap-vault'
DYNAMODB_TABLE_NAME = 'rating-metrics'
SNS_TOPIC_ARN = 'arn:aws:sns:us-east-1:123456789012:bridgethegap-notifications'  # Replace with actual ARN
CHIME_MEETING_ROOM = 'masterclass-chime-id-9999'  # If applicable

def delete_s3_bucket():
    """Delete S3 bucket and all objects"""
    try:
        s3 = boto3.client('s3', region_name=AWS_REGION)

        # Delete all objects in the bucket
        response = s3.list_objects_v2(Bucket=S3_BUCKET_NAME)
        if 'Contents' in response:
            for obj in response['Contents']:
                s3.delete_object(Bucket=S3_BUCKET_NAME, Key=obj['Key'])
                print(f"Deleted S3 object: {obj['Key']}")

        # Delete the bucket
        s3.delete_bucket(Bucket=S3_BUCKET_NAME)
        print(f"Deleted S3 bucket: {S3_BUCKET_NAME}")

    except Exception as e:
        print(f"Error deleting S3 bucket: {e}")

def delete_dynamodb_table():
    """Delete DynamoDB table"""
    try:
        dynamodb = boto3.client('dynamodb', region_name=AWS_REGION)
        dynamodb.delete_table(TableName=DYNAMODB_TABLE_NAME)
        print(f"Deleted DynamoDB table: {DYNAMODB_TABLE_NAME}")
    except Exception as e:
        print(f"Error deleting DynamoDB table: {e}")

def delete_sns_topic():
    """Delete SNS topic"""
    try:
        sns = boto3.client('sns', region_name=AWS_REGION)
        sns.delete_topic(TopicArn=SNS_TOPIC_ARN)
        print(f"Deleted SNS topic: {SNS_TOPIC_ARN}")
    except Exception as e:
        print(f"Error deleting SNS topic: {e}")

def delete_chime_resources():
    """Delete Chime meeting resources if any"""
    try:
        chime = boto3.client('chime', region_name=AWS_REGION)
        # Note: Chime resources might need specific ARNs or IDs
        # This is a placeholder - adjust based on actual Chime usage
        print("Chime resources deletion - implement based on actual resources created")
    except Exception as e:
        print(f"Error deleting Chime resources: {e}")

def delete_ec2_instances():
    """Delete EC2 instances if running"""
    try:
        ec2 = boto3.client('ec2', region_name=AWS_REGION)

        # Get instances with specific tag
        response = ec2.describe_instances(
            Filters=[
                {'Name': 'tag:Name', 'Values': ['BridgeTheGap-App']},
                {'Name': 'instance-state-name', 'Values': ['running', 'stopped']}
            ]
        )

        instance_ids = []
        for reservation in response['Reservations']:
            for instance in reservation['Instances']:
                instance_ids.append(instance['InstanceId'])

        if instance_ids:
            ec2.terminate_instances(InstanceIds=instance_ids)
            print(f"Terminated EC2 instances: {instance_ids}")
        else:
            print("No EC2 instances found with tag 'BridgeTheGap-App'")

    except Exception as e:
        print(f"Error deleting EC2 instances: {e}")

def delete_rds_database():
    """Delete RDS database if used"""
    try:
        rds = boto3.client('rds', region_name=AWS_REGION)
        # If using RDS instead of SQLite, implement deletion here
        print("RDS deletion - implement if using RDS database")
    except Exception as e:
        print(f"Error deleting RDS database: {e}")

def main():
    print("Starting AWS resource cleanup for BridgeTheGap project...")
    print("WARNING: This will permanently delete all resources!")
    print()

    # Confirm deletion
    confirm = input("Are you sure you want to delete all AWS resources? (type 'YES' to confirm): ")
    if confirm != 'YES':
        print("Cleanup cancelled.")
        return

    # Delete resources
    delete_s3_bucket()
    delete_dynamodb_table()
    delete_sns_topic()
    delete_chime_resources()
    delete_ec2_instances()
    delete_rds_database()

    print()
    print("Cleanup completed. Please check AWS console to ensure all resources are deleted.")
    print("Note: Some resources may take time to fully delete.")

if __name__ == '__main__':
    main()