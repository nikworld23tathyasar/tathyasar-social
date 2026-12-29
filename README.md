# Tathyasar social

Posts for [@tathyasar](https://www.instagram.com/tathyasar/) and the script that publishes them.

- `posts/YYYY-MM-DD-HHMM/`: one post, India time. Without a time it means 19:00. Only folders with a file named `approved` are published.
- `make_post.py`: makes the pictures or video from `post.json`.
- `post.py`: publishes approved posts when their time comes. Run by GitHub Actions.
