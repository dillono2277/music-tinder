"""Command-line entry point for Music Tinder."""

from .deezer import get_related_artists, get_top_tracks, search_artists


def main(query="Kanye West"):
    artists = search_artists(query)

    if not artists:
        print("Artist not found")
        return

    artist = artists[0]
    print("Artist:", artist["name"])
    print("ID:", artist["id"])

    print("\nTop tracks:")
    for track in get_top_tracks(artist["id"]):
        print(f"- {track['title']}")

    print("\nRelated artists:")
    for related in get_related_artists(artist["id"]):
        print(f"\n{related['name']}")
        for track in get_top_tracks(related["id"], limit=5):
            print(f"  - {track['title']}")


if __name__ == "__main__":
    main()
