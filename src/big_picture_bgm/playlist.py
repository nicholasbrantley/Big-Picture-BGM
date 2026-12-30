import mutagen
import pygame
import random

# App modules
from .tracks import find_tracks, track_label

# Playlist class for managing music tracks and playback
class Playlist:
    def __init__(self, folder, overlay):
        self.folder = folder
        self.overlay = overlay
        self.label = ""
        self.tracks = []
        self.queue = []
        self.length = float("inf")
        self.scan()
        self.current = None

    def set_folder(self, folder):
        # Switch music folders; don't change if the new one has no music.
        try:
            if not find_tracks(folder):
                # No music found in the new folder
                return False
        except OSError:
            # Error accessing the new folder
            return False

        # successfully switched to the new folder
        self.folder = folder
        self.scan()

        return True

    def scan(self):
        # Add/remove tracks from the shuffle order.
        try:
            # Find all tracks in the current folder
            found = find_tracks(self.folder)
        except OSError:
            # Error accessing the current folder
            return
            
        # Determine which tracks are new and which are removed
        new = found - set(self.tracks)
        self.tracks = sorted(found)
        self.queue = [t for t in self.queue if t in found]
        for track in new:  # new songs get a random spot in the current round
            self.queue.insert(random.randint(0, len(self.queue)), track)
            print("Added: ", track.name)

    def play_next(self):
        if not self.tracks:
            # No tracks available to play
            return
        if not self.queue: 
            # reshuffle after every track has played
            self.queue = random.sample(self.tracks, len(self.tracks))
            # don't start the new round with the track that just played
            if len(self.queue) > 1 and self.queue[-1] == self.current:
                i = random.randrange(len(self.queue) - 1)
                self.queue[i], self.queue[-1] = self.queue[-1], self.queue[i]
        
        # Select the next track to play
        track = self.queue.pop()
        self.current = track

        try:
            info = mutagen.File(track, easy=True)
            length = info.info.length if info else float("inf")
            pygame.mixer.music.set_volume(0)
            pygame.mixer.music.load(track)
            pygame.mixer.music.play()
            self.length = length
            self.label = track_label(track, info)
            self.overlay.show(self.label)
            print("Playing: ", track.name)
        except (pygame.error, mutagen.MutagenError, OSError) as error:
            # Skip the track if there is an error loading or playing it
            print("Skipping: ", track.name, error)

    def volume(self, volume, crossfade_duration_ms, muted):
        # Volume for the current position: ramps up at the start, down at the end.
        pos = max(pygame.mixer.music.get_pos(), 0)
        ramp = 1.0 if crossfade_duration_ms == 0 else min(pos, self.length * 1000 - pos) / crossfade_duration_ms
        return 0.0 if muted else volume * max(0.0, min(1.0, ramp))
