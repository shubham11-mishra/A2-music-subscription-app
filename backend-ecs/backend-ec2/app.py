from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError
from flask import Flask, request, jsonify
from flask_cors import CORS


REGION = "us-east-1"
BUCKET_NAME = "music-subscription-images-s4078183"

app = Flask(__name__)
CORS(app)

dynamodb = boto3.resource("dynamodb", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)

login_table = dynamodb.Table("login")
music_table = dynamodb.Table("music")
subscriptions_table = dynamodb.Table("subscriptions")


def convert_decimal(value):
    if isinstance(value, list):
        return [convert_decimal(item) for item in value]

    if isinstance(value, dict):
        return {key: convert_decimal(val) for key, val in value.items()}

    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)

    return value


def add_presigned_image_url(item):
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


@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "EC2 backend is running"})


@app.route("/login", methods=["POST"])
def login_user():
    body = request.get_json() or {}

    email = body.get("email")
    password = body.get("password")

    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    result = login_table.get_item(Key={"email": email})
    user = result.get("Item")

    if not user or user.get("password") != password:
        return jsonify({"message": "email or password is invalid"}), 401

    return jsonify({
        "message": "Login successful",
        "user": {
            "email": user["email"],
            "user_name": user["user_name"]
        }
    })


@app.route("/register", methods=["POST"])
def register_user():
    body = request.get_json() or {}

    email = body.get("email")
    user_name = body.get("user_name")
    password = body.get("password")

    if not email or not user_name or not password:
        return jsonify({"message": "Email, username and password are required"}), 400

    try:
        login_table.put_item(
            Item={
                "email": email,
                "user_name": user_name,
                "password": password
            },
            ConditionExpression="attribute_not_exists(email)"
        )

        return jsonify({"message": "Registration successful"}), 201

    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return jsonify({"message": "The email already exists"}), 409

        return jsonify({"message": "Registration failed"}), 500


@app.route("/music", methods=["GET"])
def query_music():
    title = request.args.get("title")
    artist = request.args.get("artist")
    year = request.args.get("year")
    album = request.args.get("album")

    if not title and not artist and not year and not album:
        return jsonify({"message": "At least one query field is required"}), 400

    filter_expression = None

    if title:
        filter_expression = Attr("title").eq(title)

    if year:
        year_filter = Attr("year").eq(int(year))
        filter_expression = year_filter if filter_expression is None else filter_expression & year_filter

    if album:
        album_filter = Attr("album").eq(album)
        filter_expression = album_filter if filter_expression is None else filter_expression & album_filter

    if artist:
        query_args = {
            "KeyConditionExpression": Key("artist").eq(artist)
        }

        if filter_expression:
            query_args["FilterExpression"] = filter_expression

        result = music_table.query(**query_args)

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

    else:
        result = music_table.scan(FilterExpression=filter_expression)

    items = result.get("Items", [])

    if not items:
        return jsonify({"message": "No result is retrieved. Please query again"}), 404

    items = [add_presigned_image_url(item) for item in items]

    return jsonify({
        "message": "Results retrieved",
        "items": convert_decimal(items)
    })


@app.route("/subscriptions", methods=["GET"])
def get_subscriptions():
    email = request.args.get("email")

    if not email:
        return jsonify({"message": "Email is required"}), 400

    result = subscriptions_table.query(
        KeyConditionExpression=Key("email").eq(email)
    )

    items = result.get("Items", [])
    items = [add_presigned_image_url(item) for item in items]

    return jsonify({
        "message": "Subscriptions retrieved",
        "items": convert_decimal(items)
    })


@app.route("/subscriptions", methods=["POST"])
def add_subscription():
    body = request.get_json() or {}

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
        return jsonify({"message": "Missing subscription details"}), 400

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

    return jsonify({
        "message": "Song subscribed successfully",
        "item": convert_decimal(item)
    }), 201


@app.route("/subscriptions", methods=["DELETE"])
def remove_subscription():
    email = request.args.get("email")
    song_id = request.args.get("song_id")

    if not email or not song_id:
        return jsonify({"message": "Email and song_id are required"}), 400

    subscriptions_table.delete_item(
        Key={
            "email": email,
            "song_id": song_id
        }
    )

    return jsonify({"message": "Subscription removed successfully"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)