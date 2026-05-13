from decimal import Decimal
import json
import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError

REGION = "us-east-1"
BUCKET_NAME = "music-subscription-images-s4078183"

dynamodb = boto3.resource("dynamodb", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)

login_table = dynamodb.Table("login")
music_table = dynamodb.Table("music")
subscriptions_table = dynamodb.Table("subscriptions")


def decimal_default(obj):
    if isinstance(obj, Decimal):
        if obj % 1 == 0:
            return int(obj)
        return float(obj)
    raise TypeError


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS"
        },
        "body": json.dumps(body, default=decimal_default)
    }


def get_body(event):
    if not event.get("body"):
        return {}

    if isinstance(event["body"], dict):
        return event["body"]

    return json.loads(event["body"])


def add_presigned_image_url(item):
    """
    S3 bucket can stay private.
    Backend creates temporary secure image URL for frontend.
    """
    s3_key = item.get("s3_image_key")

    if s3_key:
        item["image_url"] = s3.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": s3_key
            },
            ExpiresIn=3600
        )
    else:
        item["image_url"] = item.get("s3_image_url", item.get("img_url", ""))

    return item


# -----------------------------
# AUTH
# -----------------------------
def login_user(event):
    body = get_body(event)

    email = body.get("email")
    password = body.get("password")

    if not email or not password:
        return response(400, {"message": "Email and password are required"})

    result = login_table.get_item(Key={"email": email})
    user = result.get("Item")

    if not user or user.get("password") != password:
        return response(401, {"message": "email or password is invalid"})

    return response(200, {
        "message": "Login successful",
        "user": {
            "email": user["email"],
            "user_name": user["user_name"]
        }
    })


def register_user(event):
    body = get_body(event)

    email = body.get("email")
    user_name = body.get("user_name")
    password = body.get("password")

    if not email or not user_name or not password:
        return response(400, {"message": "Email, username and password are required"})

    try:
        login_table.put_item(
            Item={
                "email": email,
                "user_name": user_name,
                "password": password
            },
            ConditionExpression="attribute_not_exists(email)"
        )

        return response(201, {"message": "Registration successful"})

    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return response(409, {"message": "The email already exists"})

        return response(500, {"message": "Registration failed"})


# -----------------------------
# MUSIC QUERY
# -----------------------------
def query_music(event):
    params = event.get("queryStringParameters") or {}

    title = params.get("title")
    artist = params.get("artist")
    year = params.get("year")
    album = params.get("album")

    if not title and not artist and not year and not album:
        return response(400, {"message": "At least one query field is required"})

    filter_expression = None

    if title:
        filter_expression = Attr("title").eq(title)

    if year:
        year_filter = Attr("year").eq(int(year))
        filter_expression = year_filter if filter_expression is None else filter_expression & year_filter

    if album:
        album_filter = Attr("album").eq(album)
        filter_expression = album_filter if filter_expression is None else filter_expression & album_filter

    # Best case: artist is provided, use Query on main table partition key
    if artist:
        query_args = {
            "KeyConditionExpression": Key("artist").eq(artist)
        }

        if filter_expression:
            query_args["FilterExpression"] = filter_expression

        result = music_table.query(**query_args)

    # Second best case: title is provided, use GSI
    elif title:
        query_args = {
            "IndexName": "title-index",
            "KeyConditionExpression": Key("title").eq(title)
        }

        extra_filter = None

        if year:
            extra_filter = Attr("year").eq(int(year))

        if album:
            album_filter = Attr("album").eq(album)
            extra_filter = album_filter if extra_filter is None else extra_filter & album_filter

        if extra_filter:
            query_args["FilterExpression"] = extra_filter

        result = music_table.query(**query_args)

    # If only year or album is provided, Scan is needed
    else:
        result = music_table.scan(FilterExpression=filter_expression)

    items = result.get("Items", [])

    if not items:
        return response(404, {"message": "No result is retrieved. Please query again"})

    items = [add_presigned_image_url(item) for item in items]

    return response(200, {
        "message": "Results retrieved",
        "items": items
    })


# -----------------------------
# SUBSCRIPTIONS
# -----------------------------
def get_subscriptions(event):
    params = event.get("queryStringParameters") or {}
    email = params.get("email")

    if not email:
        return response(400, {"message": "Email is required"})

    result = subscriptions_table.query(
        KeyConditionExpression=Key("email").eq(email)
    )

    items = result.get("Items", [])
    items = [add_presigned_image_url(item) for item in items]

    return response(200, {
        "message": "Subscriptions retrieved",
        "items": items
    })


def add_subscription(event):
    body = get_body(event)

    email = body.get("email")
    artist = body.get("artist")
    song_id = body.get("song_id")
    title = body.get("title")
    year = body.get("year")
    album = body.get("album")
    s3_image_key = body.get("s3_image_key", "")
    s3_image_url = body.get("s3_image_url", "")
    img_url = body.get("img_url", "")

    if not email or not artist or not song_id or not title:
        return response(400, {"message": "Missing subscription details"})

    # Use artist + song_id to avoid duplicate subscription key problem
    subscription_id = f"{artist}#{song_id}"

    item = {
        "email": email,
        "song_id": subscription_id,
        "music_song_id": song_id,
        "artist": artist,
        "title": title,
        "year": int(year),
        "album": album,
        "s3_image_key": s3_image_key,
        "s3_image_url": s3_image_url,
        "img_url": img_url
    }

    subscriptions_table.put_item(Item=item)

    return response(201, {
        "message": "Song subscribed successfully",
        "item": item
    })


def remove_subscription(event):
    params = event.get("queryStringParameters") or {}

    email = params.get("email")
    song_id = params.get("song_id")

    if not email or not song_id:
        return response(400, {"message": "Email and song_id are required"})

    subscriptions_table.delete_item(
        Key={
            "email": email,
            "song_id": song_id
        }
    )

    return response(200, {"message": "Subscription removed successfully"})


# -----------------------------
# MAIN ROUTER
# -----------------------------
def lambda_handler(event, context):
    method = event.get("httpMethod")
    path = event.get("path", "")

    if method == "OPTIONS":
        return response(200, {"message": "CORS OK"})

    try:
        if path == "/login" and method == "POST":
            return login_user(event)

        if path == "/register" and method == "POST":
            return register_user(event)

        if path == "/music" and method == "GET":
            return query_music(event)

        if path == "/subscriptions" and method == "GET":
            return get_subscriptions(event)

        if path == "/subscriptions" and method == "POST":
            return add_subscription(event)

        if path == "/subscriptions" and method == "DELETE":
            return remove_subscription(event)

        return response(404, {"message": "Route not found"})

    except Exception as e:
        print("ERROR:", str(e))
        return response(500, {
            "message": "Internal server error",
            "error": str(e)
        })