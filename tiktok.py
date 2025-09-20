import requests
import json
import random
import time
import os
import re
import subprocess
from bs4 import BeautifulSoup
from urllib.parse import urlparse, unquote
from fake_useragent import UserAgent
from tqdm import tqdm

# Initialize UserAgent for random user agents
ua = UserAgent()

def get_random_headers():
    """Generate random headers for each request using fake-useragent"""
    return {
        'User-Agent': ua.random,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }

def create_directories():
    """Create necessary directories for storing videos"""
    # Main DCIM directory path
    dcim_path = "/storage/emulated/0/DCIM"
    mp4_path = os.path.join(dcim_path, "mp4")
    
    try:
        # Create DCIM directory if it doesn't exist
        if not os.path.exists(dcim_path):
            os.makedirs(dcim_path, exist_ok=True)
            print(f"📁 Created directory: {dcim_path}")
        
        # Create mp4 subdirectory
        if not os.path.exists(mp4_path):
            os.makedirs(mp4_path, exist_ok=True)
            print(f"📁 Created directory: {mp4_path}")
            
        return mp4_path
    except PermissionError:
        print("❌ Permission denied. Trying alternative path...")
        # Fallback to app's internal storage or current directory
        fallback_path = os.path.join(os.getcwd(), "downloads", "mp4")
        os.makedirs(fallback_path, exist_ok=True)
        return fallback_path
    except Exception as e:
        print(f"❌ Error creating directories: {str(e)}")
        # Fallback to current directory
        fallback_path = os.path.join(os.getcwd(), "mp4")
        os.makedirs(fallback_path, exist_ok=True)
        return fallback_path

def update_media_store(file_path):
    """Update Android's Media Store to make the video visible in gallery"""
    try:
        # Method 1: Using am broadcast command
        cmd = f'am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file://{file_path}'
        subprocess.run(cmd, shell=True, capture_output=True)
        
        # Method 2: Using media scanner
        cmd2 = f'am broadcast -a android.intent.action.MEDIA_MOUNTED -d file:///storage/emulated/0/'
        subprocess.run(cmd2, shell=True, capture_output=True)
        
        print("📱 Updated media store for gallery visibility")
        return True
    except Exception as e:
        print(f"⚠️  Could not update media store: {str(e)}")
        return False

def clear_screen():
    """Clear the terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_banner():
    """Print a Telegram-like banner"""
    clear_screen()
    print("┌─────────────────────────────────────────────────────┐")
    print("│                  TIKTOK DOWNLOADER BOT              │")
    print("├─────────────────────────────────────────────────────┤")
    print("│  Send me a TikTok URL and I'll download the video   │")
    print("│  Videos will be saved to /storage/emulated/0/DCIM/mp4 │")
    print("└─────────────────────────────────────────────────────┘")
    print()

def print_video_info(video_info):
    """Print video information in a Telegram-like format"""
    print("📋 VIDEO INFORMATION")
    print("├─────────────────────────────────────────────────────")
    print(f"│ Title: {video_info.get('title', 'N/A')}")
    print(f"│ Video ID: {video_info.get('video_id', 'N/A')}")
    print("└─────────────────────────────────────────────────────")
    print()

def print_download_options(download_links):
    """Print download options in a Telegram-like format"""
    print("⬇️  AVAILABLE DOWNLOAD OPTIONS")
    print("├─────────────────────────────────────────────────────")
    
    for i, link in enumerate(download_links, 1):
        emoji = "🎥" if "MP4" in link['type'] else "🎵"
        print(f"│ {i}. {emoji} {link['type']} - {link['quality']}")
    
    print(f"│ {len(download_links) + 1}. ❌ Exit")
    print("└─────────────────────────────────────────────────────")
    print()

def download_file(url, download_dir, filename):
    """Download a file with progress bar using tqdm"""
    try:
        # Full file path
        full_path = os.path.join(download_dir, filename)
        
        headers = get_random_headers()
        response = requests.get(url, headers=headers, stream=True)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        block_size = 1024  # 1 KB
        
        print(f"📥 Downloading: {filename}")
        print(f"📂 Saving to: {full_path}")
        
        with open(full_path, 'wb') as f:
            with tqdm(total=total_size, unit='B', unit_scale=True, unit_divisor=1024) as pbar:
                for data in response.iter_content(block_size):
                    f.write(data)
                    pbar.update(len(data))
        
        print(f"✅ Download completed: {filename}")
        
        # Update media store for gallery visibility
        if full_path.startswith("/storage/emulated/0/"):
            update_media_store(full_path)
        
        return True, full_path
        
    except Exception as e:
        print(f"❌ Error downloading file: {str(e)}")
        return False, None

def extract_video_info(html_content):
    """Extract video information from HTML content"""
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Extract download links
    download_links = []
    download_buttons = soup.select('.dl-action a.tik-button-dl')
    
    for button in download_buttons:
        href = button.get('href', '')
        text = button.get_text(strip=True)
        
        # Determine the type of download
        if 'MP4 [1]' in text:
            download_type = 'Standard MP4'
            quality = 'Standard'
        elif 'MP4 [2]' in text:
            download_type = 'Alternative MP4'
            quality = 'Standard'
        elif 'MP4 HD' in text:
            download_type = 'MP4'
            quality = 'HD'
        elif 'MP3' in text:
            download_type = 'Audio'
            quality = '128kbps'
        else:
            download_type = 'Unknown'
            quality = 'Unknown'
        
        download_links.append({
            'url': href,
            'text': text,
            'type': download_type,
            'quality': quality
        })
    
    # Extract video information
    video_info = {}
    
    # Video title
    title_element = soup.select_one('.content h3')
    if title_element:
        video_info['title'] = title_element.get_text(strip=True)
    
    # Video ID
    video_id_element = soup.select_one('#TikTokId')
    if video_id_element:
        video_info['video_id'] = video_id_element.get('value', '')
    
    return video_info, download_links

def get_video_info(tiktok_url):
    """Get TikTok video information and download links"""
    headers = get_random_headers()
    headers.update({
        'accept': '*/*',
        'accept-language': 'en-US,en;q=0.9',
        'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'origin': 'https://tikdownloader.io',
        'referer': 'https://tikdownloader.io/en',
        'x-requested-with': 'XMLHttpRequest',
    })
    
    data = {
        'q': tiktok_url,
        'lang': 'en',
    }
    
    try:
        print("🔍 Contacting TikTok API...")
        response = requests.post('https://tikdownloader.io/api/ajaxSearch', headers=headers, data=data, timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('status') == 'ok':
                html_content = result.get('data', '')
                video_info, download_links = extract_video_info(html_content)
                
                return {
                    'success': True,
                    'video_info': video_info,
                    'download_links': download_links
                }
            else:
                return {'success': False, 'error': 'API returned an error status'}
                
        else:
            return {'success': False, 'error': f'Request failed with status code: {response.status_code}'}
            
    except requests.exceptions.Timeout:
        return {'success': False, 'error': 'Request timed out. Please try again.'}
    except requests.exceptions.ConnectionError:
        return {'success': False, 'error': 'Connection error. Please check your internet connection.'}
    except Exception as e:
        return {'success': False, 'error': f'Request exception: {str(e)}'}

def main():
    """Main application function with Telegram-like interface"""
    # Create download directory structure
    download_dir = create_directories()
    print(f"📂 Download directory: {download_dir}")
    print()
    
    print_banner()
    
    while True:
        # Get TikTok URL from user
        print("💬 Send me a TikTok URL (or type 'exit' to quit):")
        tiktok_url = input("> ").strip()
        
        if tiktok_url.lower() in ['exit', 'quit', 'q']:
            print("👋 Goodbye!")
            break
            
        if not tiktok_url:
            continue
            
        # Check if it's a valid TikTok URL
        if not re.match(r'https?://(vm|vt|www)\.tiktok\.com/.+', tiktok_url):
            print("❌ Please enter a valid TikTok URL")
            time.sleep(1)
            continue
        
        print("⏳ Processing your request...")
        
        # Get video information
        result = get_video_info(tiktok_url)
        
        if not result['success']:
            print(f"❌ Error: {result['error']}")
            time.sleep(2)
            continue
        
        video_info = result['video_info']
        download_links = result['download_links']
        
        while True:
            print_banner()
            print_video_info(video_info)
            print_download_options(download_links)
            
            try:
                choice = input("Select an option: ").strip()
                
                if choice.isdigit():
                    choice = int(choice)
                    
                    if 1 <= choice <= len(download_links):
                        selected_link = download_links[choice - 1]
                        
                        # Generate filename with timestamp for uniqueness
                        timestamp = int(time.time())
                        file_ext = ".mp4" if "MP4" in selected_link['type'] else ".mp3"
                        
                        # Clean title for filename
                        safe_title = "".join(c for c in video_info.get('title', 'tiktok_video') 
                                           if c.isalnum() or c in (' ', '-', '_')).rstrip()
                        safe_title = safe_title[:50]  # Limit length
                        
                        # Create filename
                        filename = f"{safe_title}_{video_info.get('video_id', timestamp)}{file_ext}"
                        
                        # Download the file
                        print()
                        success, file_path = download_file(selected_link['url'], download_dir, filename)
                        
                        if success:
                            print(f"\n✅ Download completed successfully!")
                            print(f"📂 Saved to: {file_path}")
                            print(f"📱 Video should now be visible in your gallery app")
                        else:
                            print("\n❌ Download failed")
                        
                        input("\nPress Enter to continue...")
                        break
                        
                    elif choice == len(download_links) + 1:
                        break
                    else:
                        print("❌ Invalid option. Please try again.")
                        time.sleep(1)
                else:
                    print("❌ Please enter a valid number.")
                    time.sleep(1)
                    
            except ValueError:
                print("❌ Please enter a valid number.")
                time.sleep(1)
        
        print_banner()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ An unexpected error occurred: {str(e)}")
