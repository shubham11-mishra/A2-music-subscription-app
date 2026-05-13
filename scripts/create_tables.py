import boto3

# Connect to DynamoDB
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

# -----------------------------
# 1. LOGIN TABLE
# -----------------------------
try:
    table = dynamodb.create_table(
        TableName='login',
        KeySchema=[
            {'AttributeName': 'email', 'KeyType': 'HASH'}
        ],
        AttributeDefinitions=[
            {'AttributeName': 'email', 'AttributeType': 'S'}
        ],
        BillingMode='PAY_PER_REQUEST'
    )
    print("Login table created")
except Exception as e:
    print("Login table:", e)

# -----------------------------
# 2. MUSIC TABLE
# -----------------------------
try:
    table = dynamodb.create_table(
        TableName='music',
        KeySchema=[
            {'AttributeName': 'artist', 'KeyType': 'HASH'},
            {'AttributeName': 'song_id', 'KeyType': 'RANGE'}
        ],
        AttributeDefinitions=[
            {'AttributeName': 'artist', 'AttributeType': 'S'},
            {'AttributeName': 'song_id', 'AttributeType': 'S'},
            {'AttributeName': 'title', 'AttributeType': 'S'},
            {'AttributeName': 'year', 'AttributeType': 'N'}
        ],
        GlobalSecondaryIndexes=[
            {
                'IndexName': 'title-index',
                'KeySchema': [
                    {'AttributeName': 'title', 'KeyType': 'HASH'},
                    {'AttributeName': 'artist', 'KeyType': 'RANGE'}
                ],
                'Projection': {'ProjectionType': 'ALL'}
            }
        ],
        LocalSecondaryIndexes=[
            {
                'IndexName': 'year-index',
                'KeySchema': [
                    {'AttributeName': 'artist', 'KeyType': 'HASH'},
                    {'AttributeName': 'year', 'KeyType': 'RANGE'}
                ],
                'Projection': {'ProjectionType': 'ALL'}
            }
        ],
        BillingMode='PAY_PER_REQUEST'
    )
    print("Music table created")
except Exception as e:
    print("Music table:", e)

# -----------------------------
# 3. SUBSCRIPTIONS TABLE
# -----------------------------
try:
    table = dynamodb.create_table(
        TableName='subscriptions',
        KeySchema=[
            {'AttributeName': 'email', 'KeyType': 'HASH'},
            {'AttributeName': 'song_id', 'KeyType': 'RANGE'}
        ],
        AttributeDefinitions=[
            {'AttributeName': 'email', 'AttributeType': 'S'},
            {'AttributeName': 'song_id', 'AttributeType': 'S'}
        ],
        BillingMode='PAY_PER_REQUEST'
    )
    print("Subscriptions table created")
except Exception as e:
    print("Subscriptions table:", e)