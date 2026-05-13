import json
import os
import mimetypes
from urllib.parse import urlparse

import boto3
import requests


REGION = "us-east-1"
BUCKET_NAME = "music-subscription-images-s4078183"

dynamodb = boto3.resource("dynamodb", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)

music_table = dynamodb.Table("music")


def safe_filename(url):
    parsed_url = urlparse(url)
    filename = os.path.basename(parsed_url.path)

    if not filename:
        filename = "artist-image.jpg"

    return filename.replace(" ", "_")


def upload_image(img_url):
    filename = safe_filename(img_url)
    s3_key = f"artist-images/{filename}"

    response = requests.get(img_url, timeout=20)
    response.raise_for_status()

    content_type, _ = mimetypes.guess_type(filename)
    if content_type is None:
        content_type = "image/jpeg"

    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=s3_key,
        Body=response.content,
        ContentType=content_type
    )

    s3_url = f"https://{BUCKET_NAME}.s3.{REGION}.amazonaws.com/{s3_key}"

    return s3_key, s3_url


def update_music_item(song, s3_key, s3_url):
    title = song["title"]
    artist = song["artist"]
    year = int(song["year"])
    album = song["album"]

    song_id = f"{title}#{year}#{album}"

    music_table.update_item(
        Key={
            "artist": artist,
            "song_id": song_id
        },
        UpdateExpression="SET s3_image_key = :key, s3_image_url = :url",
        ExpressionAttributeValues={
            ":key": s3_key,
            ":url": s3_url
        }
    )


def main():
    with open("2026a2_songs.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    songs = data["songs"]

    uploaded_images = {}

    for song in songs:
        img_url = song["img_url"]

        if img_url not in uploaded_images:
            print(f"Uploading image: {img_url}")
            s3_key, s3_url = upload_image(img_url)
            uploaded_images[img_url] = {
                "s3_key": s3_key,
                "s3_url": s3_url
            }

        update_music_item(
            song,
            uploaded_images[img_url]["s3_key"],
            uploaded_images[img_url]["s3_url"]
        )

    print("All artist images uploaded to S3")
    print("DynamoDB music table updated with S3 image details")


if __name__ == "__main__":
    main()