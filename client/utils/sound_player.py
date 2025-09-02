from threading import Thread, Event

#class for handling multiple sounds/songs
class SoundPlayer:
    def __init__(self, **sounds):
        self.sounds = {}
        if sounds:
            self.sounds = sounds
        
        self.set_volume(0.5)
        self.thread_event = Event()
    
    def add_sounds(self, **sounds):
        for key, value in sounds.items():
            self.sounds[key] = value
    
    def remove_sounds(self, *sounds):
        for key in sounds:
            self.sounds.pop(key)

    def play_sound(self, sound):
        if sound in self.sounds.keys():
            self.sounds[sound].play(0)
        else:
            raise Exception("Sound doesn't exist")
    
    def loop_sound(self, sound, loops = 1):
        if sound in self.sounds.keys():
            self.sounds[sound].play(loops)
        else:
            raise Exception("Sound doesn't exist")
    
    #plays loaded sounds as list of songs
    def play_soundtrack(self):
        if len(self.sounds) == 0: raise Exception("No sounds to play in soundtrack!")#or put return
        self.thread_event.clear()
        Thread(target = self.__soundtrack, args = [], daemon = True).start()

    #the thread that goes through the songs in the background
    def __soundtrack(self):
        while not self.thread_event.is_set():#loops the list when it goes through all the songs
            for song in self.sounds.values():#goes through all the songs
                song.play()
                self.thread_event.wait(timeout = song.get_length() + 1)#waits till song ends or flag set
                song.stop()
                if self.thread_event.is_set(): break
    
    def stop_soundtrack(self):
        self.thread_event.set()
    
    def restart_soundtrack(self):
        self.stop_soundtrack()
        self.play_soundtrack()
    
    def stop_sound(self, sound):
        if sound in self.sounds.keys():
            self.sounds[sound].stop()
        else:
            raise Exception("Sound doesn't exist")
    
    def set_volume(self, volume = 0, sounds: list[str] = None):
        if sounds == None:
            for sound in self.sounds.values():
                sound.set_volume(volume)
        else:
            if not isinstance(sounds, list) and not isinstance(sounds, tuple):
                raise Exception("Must pass iterable of sound names.")
            for sound in sounds:
                if sound in self.sounds.keys():
                    self.sounds[sound].set_volume(volume)
    
    def change_volume_by(self, amount = 0, sounds: list[str] = None):
        if sounds == None:
            for sound in self.sounds.values():
                tmp = sound.get_volume() + amount
                tmp = max(0, min(tmp, 1))
                sound.set_volume(tmp)
        else:
            if not isinstance(sounds, list) and not isinstance(sounds, tuple):
                raise Exception("Must pass list or tuple of sounds.")
            for sound in sounds:
                if sound in self.sounds.keys():
                    tmp = sound.get_volume() + amount
                    tmp = max(0, min(tmp, 1))
                    self.sounds[sound].set_volume(tmp)
    
    def get_sound(self, sound: str):
        if sound in self.sounds.keys():
            return self.sounds[sound]
        else:
            raise Exception("Sound doesn't exist")