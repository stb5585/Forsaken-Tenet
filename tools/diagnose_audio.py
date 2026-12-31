#!/usr/bin/env python3
"""
Sound System Diagnostic Tool
Checks common audio issues and provides troubleshooting steps.
"""

import os
import subprocess
import sys
import time

sys.path.insert(0, ".")

print("=" * 60)
print("THE FORSAKEN TENET - SOUND DIAGNOSTIC TOOL")
print("=" * 60)

# Check 1: System audio configuration
print("\n[1] Checking system audio...")
try:
    # Check if pulseaudio is running
    result = subprocess.run(["pulseaudio", "--check"], capture_output=True, timeout=3)
    if result.returncode == 0:
        print("  ✓ PulseAudio is running")
    else:
        print("  ✗ PulseAudio is not running")
        print("    Try: pulseaudio --start")
except FileNotFoundError:
    print("  ? PulseAudio not found (may be using ALSA instead)")

except subprocess.TimeoutExpired:
    print("  ⏱ PulseAudio check timed out")

# Check 2: Test system audio with a simple command
print("\n[2] Testing system audio capability...")
test_sound = "/usr/share/sounds/alsa/Front_Center.wav"
if os.path.exists(test_sound):
    print(f"  Found test sound: {test_sound}")
    print("  Attempting to play test sound...")
    try:
        result = subprocess.run(["aplay", test_sound], capture_output=True, timeout=3)
        if result.returncode == 0:
            print("  ✓ System audio works! (You should have heard a test sound)")
        else:
            print(f"  ✗ aplay failed: {result.stderr.decode()}")
    except FileNotFoundError:
        print("  ✗ 'aplay' command not found")
    except subprocess.TimeoutExpired:
        print("  ⏱ aplay timed out (but might have played)")
else:
    print("  ? No system test sound found")

# Check 3: Test our generated sounds
print("\n[3] Testing The Forsaken Tenet sound files...")
sound_file = "src/ui_pygame/assets/sounds/menu_select.wav"
if os.path.exists(sound_file):
    print(f"  Found: {sound_file}")
    size = os.path.getsize(sound_file)
    print(f"  Size: {size} bytes")
    if size < 100:
        print("  ⚠ File is suspiciously small!")

    print("  Attempting to play with aplay...")
    try:
        result = subprocess.run(["aplay", sound_file], capture_output=True, timeout=2)
        if result.returncode == 0:
            print("  ✓ File played successfully!")
            print("    >> Did you hear a beep? If yes, Pygame mixer might be the issue.")
            print("    >> If no, your system audio might be muted/disconnected.")
        else:
            print(f"  ✗ aplay error: {result.stderr.decode()}")
    except FileNotFoundError:
        print("  ⚠ 'aplay' not available, trying paplay...")
        try:
            result = subprocess.run(["paplay", sound_file], capture_output=True, timeout=2)
            if result.returncode == 0:
                print("  ✓ File played with paplay!")
        except Exception:
            print("  ✗ Could not play file")
    except subprocess.TimeoutExpired:
        print("  ⏱ Playback timed out")
else:
    print(f"  ✗ Sound file not found: {sound_file}")
    print("    Check the installed game assets and see docs/SOUND_SYSTEM.md.")

# Check 4: Pygame audio test
print("\n[4] Testing Pygame mixer...")
try:
    import pygame

    pygame.init()
    mixer_info = pygame.mixer.get_init()
    if mixer_info:
        print(f"  ✓ Pygame mixer initialized: {mixer_info}")
        print(f"    Frequency: {mixer_info[0]} Hz")
        print(f"    Channels: {mixer_info[2]} (stereo)")

        from src.core.events import get_event_bus
        from src.ui_pygame.assets.sound_manager import get_sound_manager

        manager = get_sound_manager(event_bus=get_event_bus())
        print(f"  Sound manager enabled: {manager.enabled}")
        print(f"  Sounds directory: {manager.sounds_dir}")
        print(f"  Current master/SFX volume: {manager.master_volume}/{manager.sfx_volume}")
        resolved = manager.resolve_sfx_path("menu_select")
        if resolved is None or manager.load_sfx("menu_select") is None:
            print("  ✗ Sound manager could not load the menu_select cue")
        else:
            print(f"  ✓ Sound manager loaded {resolved}")
            print("    >> Listening for the menu cue...")
            manager.play_sfx("menu_select", volume=1.0)
            for _ in range(20):
                pygame.event.pump()
                time.sleep(0.1)
            print("    >> Did you hear it?")
    else:
        print("  ✗ Pygame mixer failed to initialize")
except Exception as e:
    print(f"  ✗ Pygame error: {e}")
finally:
    if "pygame" in globals():
        pygame.quit()

# Check 5: Environment variables
print("\n[5] Checking audio environment...")
audio_vars = ["SDL_AUDIODRIVER", "AUDIODEV", "AUDIODRIVER"]
for var in audio_vars:
    value = os.environ.get(var)
    if value:
        print(f"  {var} = {value}")
    else:
        print(f"  {var} = (not set)")

# Summary and recommendations
print("\n" + "=" * 60)
print("RECOMMENDATIONS:")
print("=" * 60)
print("""
1. If aplay/paplay worked but pygame didn't:
   - This is a pygame/SDL audio driver issue
   - Try setting: export SDL_AUDIODRIVER=alsa
   - Or try: export SDL_AUDIODRIVER=pulseaudio
   
2. If nothing played audio:
   - Check system volume: alsamixer or pavucontrol
   - Verify audio device: aplay -l
   - Check if speakers/headphones are plugged in
   
3. If you're on SSH/remote session:
   - Audio may not be forwarded
   - Try running locally on the machine
   
4. Check game integration:
   - Run the game and press arrow keys in menus
   - Each key press should trigger menu_select.wav
   - Watch for errors in terminal output
""")

print("\n" + "=" * 60)
