import boto3
import uuid
import os
import time

def append_to_env(key, value):
    env_file = '.env'
    with open(env_file, 'a') as f:
        f.write(f"\n{key}={value}\n")
    print(f"Added {key} to .env")

def init_aws_resources():
    print("Starting AWS Resource Initialization (Free Tier Focused)...")
    
    # Using the default session which will pick up credentials from .env if loaded, 
    # but since this runs standalone, we need to load dotenv
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        print("python-dotenv not installed. Trying to continue...")

    region = os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')
    
    # 1. S3 Bucket
    s3 = boto3.client('s3', region_name=region)
    bucket_name = f"bridgethegap-vault-{uuid.uuid4().hex[:8]}"
    print(f"Creating S3 Bucket: {bucket_name}...")
    try:
        if region == 'us-east-1':
            s3.create_bucket(Bucket=bucket_name)
        else:
            s3.create_bucket(Bucket=bucket_name, CreateBucketConfiguration={'LocationConstraint': region})
        print(f"SUCCESS: S3 Bucket '{bucket_name}' created.")
        append_to_env('AWS_S3_BUCKET_NAME', bucket_name)
    except Exception as e:
        print(f"FAILED to create S3 Bucket: {e}")

    # 2. DynamoDB Table
    dynamodb = boto3.client('dynamodb', region_name=region)
    table_name = "rating-metrics"
    print(f"Creating DynamoDB Table: {table_name}...")
    try:
        # Check if table already exists
        existing_tables = dynamodb.list_tables()['TableNames']
        if table_name in existing_tables:
            print(f"Table {table_name} already exists. Skipping creation.")
        else:
            dynamodb.create_table(
                TableName=table_name,
                KeySchema=[
                    {'AttributeName': 'user_id', 'KeyType': 'HASH'}  # Partition key
                ],
                AttributeDefinitions=[
                    {'AttributeName': 'user_id', 'AttributeType': 'N'}
                ],
                BillingMode='PAY_PER_REQUEST'  # Free tier friendly (On-Demand)
            )
            print(f"SUCCESS: DynamoDB Table '{table_name}' creation initiated.")
            
            # Wait for table to be active
            print("Waiting for table to become ACTIVE...")
            waiter = dynamodb.get_waiter('table_exists')
            waiter.wait(TableName=table_name)
            print("Table is now ACTIVE.")
            
        append_to_env('AWS_DYNAMODB_TABLE_NAME', table_name)
    except Exception as e:
        print(f"FAILED to create DynamoDB Table: {e}")

    # 3. SNS Topic
    sns = boto3.client('sns', region_name=region)
    topic_name = "bridgethegap-notifications"
    print(f"Creating SNS Topic: {topic_name}...")
    try:
        response = sns.create_topic(Name=topic_name)
        topic_arn = response['TopicArn']
        print(f"SUCCESS: SNS Topic created with ARN: {topic_arn}")
        append_to_env('AWS_SNS_TOPIC_ARN', topic_arn)
    except Exception as e:
        print(f"FAILED to create SNS Topic: {e}")

    print("\nAWS Initialization Complete. Your .env file has been updated dynamically.")

if __name__ == '__main__':
    init_aws_resources()
