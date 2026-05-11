import os
import boto3
import json

def get_region():
    return os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')

def upload_verification_docs(file_obj, user_id):
    """
    Uploads a document to Amazon S3 and optionally scans it with Rekognition.
    """
    bucket_name = os.environ.get('AWS_S3_BUCKET_NAME')
    if not bucket_name:
        print("[AWS WARNING] AWS_S3_BUCKET_NAME not set. Simulating upload.")
        return f"s3://simulated-bucket/user_{user_id}/{file_obj.filename}"

    s3 = boto3.client('s3', region_name=get_region())
    rekognition = boto3.client('rekognition', region_name=get_region())
    
    file_name = file_obj.filename
    s3_key = f"user_{user_id}/{file_name}"
    
    print(f"\n[AWS S3] Uploading '{file_name}' to {bucket_name}...")
    try:
        # Upload to S3
        s3.upload_fileobj(file_obj, bucket_name, s3_key)
        s3_link = f"s3://{bucket_name}/{s3_key}"
        print(f"[AWS S3] Upload successful: {s3_link}")
        
        # Call Rekognition (Free tier eligible)
        print(f"[AWS REKOGNITION] Scanning document for labels...")
        try:
            response = rekognition.detect_labels(
                Image={'S3Object': {'Bucket': bucket_name, 'Name': s3_key}},
                MaxLabels=5
            )
            labels = [label['Name'] for label in response['Labels']]
            print(f"[AWS REKOGNITION] Detected labels: {labels}")
        except Exception as e:
            print(f"[AWS REKOGNITION WARNING] Scan failed (maybe not an image?): {e}")

        return s3_link
    except Exception as e:
        print(f"[AWS S3 ERROR] Upload failed: {e}")
        return f"error://{file_name}"

def update_rating_metrics(user_id, avg_rating, review_count):
    """
    Updates Amazon DynamoDB global secondary indices.
    """
    table_name = os.environ.get('AWS_DYNAMODB_TABLE_NAME')
    if not table_name:
        print("[AWS WARNING] AWS_DYNAMODB_TABLE_NAME not set. Simulating DynamoDB update.")
        return True
        
    dynamodb = boto3.resource('dynamodb', region_name=get_region())
    table = dynamodb.Table(table_name)
    
    print(f"\n[AWS DYNAMODB] Updating Rating Metrics for User ID {user_id}...")
    try:
        # Update DynamoDB (ensure numbers are converted to strings/decimals if needed, but Boto3 handles int/float well)
        from decimal import Decimal
        table.update_item(
            Key={'user_id': int(user_id)},
            UpdateExpression="set avg_rating=:a, review_count=:r",
            ExpressionAttributeValues={
                ':a': Decimal(str(avg_rating)),
                ':r': int(review_count)
            }
        )
        print(f" -> Result: New Average Rating: {avg_rating:.1f} | Total Reviews: {review_count}\n")
        return True
    except Exception as e:
        print(f"[AWS DYNAMODB ERROR] Failed to update metrics: {e}")
        return False

def generate_ai_summary(session_id, transcript="Session transcript simulation.", subject="the session"):
    """
    Generates a summary using Amazon Bedrock. Fallback to mock if access is denied.
    """
    print(f"\n[AWS BEDROCK] Generating summary for session {session_id}...")
    try:
        bedrock = boto3.client('bedrock-runtime', region_name=get_region())
        
        # We will use amazon.titan-text-lite-v1 (cheapest, fast)
        prompt = f"Please summarize the following meeting transcript about '{subject}' into 3 key takeaways:\n\n{transcript}\n\nSummary:"
        
        body = json.dumps({
            "inputText": prompt,
            "textGenerationConfig": {
                "maxTokenCount": 200,
                "temperature": 0.7,
            }
        })

        response = bedrock.invoke_model(
            body=body, 
            modelId='amazon.titan-text-lite-v1', 
            accept='application/json', 
            contentType='application/json'
        )
        
        response_body = json.loads(response.get('body').read())
        summary = response_body.get('results')[0].get('outputText').strip()
        print("[AWS BEDROCK] Summary generated successfully.")
        return summary
    except Exception as e:
        print(f"[AWS BEDROCK WARNING] Bedrock call failed: {e}")
        print(" -> Falling back to simulated summary.")
        # Fallback simulated summary based on the subject
        import time
        time.sleep(1)
        return f"Key Takeaways regarding {subject}:\n1. Discussed fundamental concepts of {subject}.\n2. Explored practical applications and case studies.\n3. Defined action items to improve proficiency in {subject}."

def publish_notification(message, subject="BridgeTheGap Notification"):
    """
    Publishes a notification to the SNS topic.
    """
    topic_arn = os.environ.get('AWS_SNS_TOPIC_ARN')
    if not topic_arn:
        print(f"[AWS WARNING] AWS_SNS_TOPIC_ARN not set. Simulating SNS publish: {message}")
        return False
        
    sns = boto3.client('sns', region_name=get_region())
    
    print(f"\n[AWS SNS] Publishing notification to {topic_arn}...")
    try:
        sns.publish(
            TopicArn=topic_arn,
            Message=message,
            Subject=subject
        )
        print("[AWS SNS] Notification published successfully.")
        return True
    except Exception as e:
        print(f"[AWS SNS ERROR] Failed to publish notification: {e}")
        return False
