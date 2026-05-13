import json
import boto3

REGION = "us-east-1"

dynamodb = boto3.resource("dynamodb", region_name=REGION)

login_table = dynamodb.Table("login")
music_table = dynamodb.Table("music")


# -----------------------------
# 1. Load default users
# -----------------------------
def load_login_users():
    users = []

    # Replace s4078183 with your own student ID if needed
    student_id_prefix = "s4078183"

    for i in range(10):
        users.append({
            "email": f"{student_id_prefix}{i}@student.rmit.edu.au",
            "user_name": f"FirstnameLastname{i}",
            "password": f"{i}12345" if i == 0 else f"{i}23456"
        })

    # Fix passwords to match assignment pattern more clearly
    users = [
        {"email": f"{student_id_prefix}0@student.rmit.edu.au", "user_name": "FirstnameLastname0", "password": "012345"},
        {"email": f"{student_id_prefix}1@student.rmit.edu.au", "user_name": "FirstnameLastname1", "password": "123456"},
        {"email": f"{student_id_prefix}2@student.rmit.edu.au", "user_name": "FirstnameLastname2", "password": "234567"},
        {"email": f"{student_id_prefix}3@student.rmit.edu.au", "user_name": "FirstnameLastname3", "password": "345678"},
        {"email": f"{student_id_prefix}4@student.rmit.edu.au", "user_name": "FirstnameLastname4", "password": "456789"},
        {"email": f"{student_id_prefix}5@student.rmit.edu.au", "user_name": "FirstnameLastname5", "password": "567890"},
        {"email": f"{student_id_prefix}6@student.rmit.edu.au", "user_name": "FirstnameLastname6", "password": "678901"},
        {"email": f"{student_id_prefix}7@student.rmit.edu.au", "user_name": "FirstnameLastname7", "password": "789012"},
        {"email": f"{student_id_prefix}8@student.rmit.edu.au", "user_name": "FirstnameLastname8", "password": "890123"},
        {"email": f"{student_id_prefix}9@student.rmit.edu.au", "user_name": "FirstnameLastname9", "password": "901234"},
    ]

    for user in users:
        login_table.put_item(Item=user)

    print("Login users loaded successfully")


# -----------------------------
# 2. Load songs
# -----------------------------
def load_music_data():
    with open("2026a2_songs.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    songs = data["songs"]

    for song in songs:
        title = song["title"]
        artist = song["artist"]
        year = int(song["year"])
        album = song["album"]
        img_url = song["img_url"]

        # Unique sort key to avoid overwriting duplicate song titles
        song_id = f"{title}#{year}#{album}"

        item = {
            "artist": artist,
            "song_id": song_id,
            "title": title,
            "year": year,
            "album": album,
            "img_url": img_url,
            "s3_image_url": ""
        }

        music_table.put_item(Item=item)

    print(f"{len(songs)} songs loaded successfully")


if __name__ == "__main__":
    load_login_users()
    load_music_data()