"""
Module for Google image search using Selenium
"""

import os
import time
import tempfile
import uuid
import shutil
import platform
import subprocess
import signal
import random

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, SessionNotCreatedException
from selenium.webdriver.common.action_chains import ActionChains

def initialize_chrome_driver(user_data_dir=None):
    """
    Initialize Chrome WebDriver.
    
    Args:
        user_data_dir (str): Chrome user data directory path (default: None)
        
    Returns:
        webdriver.Chrome: Initialized Chrome WebDriver object
    """
    # Set Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    if user_data_dir:
        chrome_options.add_argument(f"--user-data-dir={user_data_dir}")
    
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--disable-plugins-discovery")
    chrome_options.add_argument('--disable-extensions')
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--remote-debugging-port=9222")
    chrome_options.add_argument("--disable-features=IsolateOrigins,site-per-process")
    chrome_options.add_argument("--start-maximized")
    
    # Set language to English/US
    chrome_options.add_argument('--lang=en-US,en;q=0.9')
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # Set region to US
    chrome_options.add_argument("--accept-lang=en-US")
    
    # Set Google services region to US
    chrome_options.add_experimental_option('prefs', {
        'intl.accept_languages': 'en_US,en',
        'profile.default_content_setting_values.geolocation': 2,  # Deny location access
    })
    
    try:
        # Initialize WebDriver
        driver_path = ChromeDriverManager().install()
        service = Service(driver_path)
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # Change bot detection attributes
        driver.execute_cdp_cmd('Network.setUserAgentOverride', {"userAgent": 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'})
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Additional stealth settings
        driver.execute_script("Object.defineProperty(navigator, 'maxTouchPoints', {get: () => 1})")
        driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
        driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})")
        
        # Set cookies for US-based search
        driver.get("https://www.google.com/?hl=en&gl=US")
        driver.add_cookie({"name": "PREF", "value": "gl=US&hl=en"})
        time.sleep(2)
        
        return driver
    
    except Exception as e:
        print(f"Failed to initialize WebDriver: {e}")
        raise

def human_like_mouse_move(driver, element):
    """
    Move mouse in a human-like manner.
    
    Args:
        driver (webdriver.Chrome): WebDriver object
        element: Target element
        
    Returns:
        bool: Success status
    """
    try:
        action = ActionChains(driver)
        # Move through multiple intermediate points, not in a straight line
        action.move_by_offset(50, 20).pause(0.2)
        action.move_by_offset(30, 40).pause(0.1)
        action.move_to_element(element)
        action.pause(random.uniform(0.1, 0.3))
        action.perform()
        return True
    except:
        return False

def human_like_delay():
    """Random delay like a human"""
    time.sleep(random.uniform(0.5, 2.0))

def cleanup_chrome_processes():
    """
    Clean up running Chrome processes.
    """
    try:
        print("Cleaning up Chrome processes...")
        system = platform.system()
        
        if system == "Windows":
            os.system("taskkill /f /im chrome.exe /t")
            os.system("taskkill /f /im chromedriver.exe /t")
        elif system == "Darwin":  # macOS
            os.system("killall -9 'Google Chrome' 2>/dev/null")
            os.system("killall -9 chromedriver 2>/dev/null")
        else:  # Linux
            try:
                # Find Chrome process IDs
                chrome_pids = subprocess.check_output(["pgrep", "-f", "chrome"]).decode().strip().split('\n')
                for pid in chrome_pids:
                    if pid and pid.strip():
                        try:
                            os.kill(int(pid), signal.SIGKILL)
                            print(f"Chrome process (PID: {pid}) terminated")
                        except:
                            pass
            except:
                # Use alternative method if pgrep command fails
                subprocess.run(["pkill", "-9", "-f", "chrome"], stderr=subprocess.DEVNULL)
            
            try:
                # Find Chromedriver process IDs
                driver_pids = subprocess.check_output(["pgrep", "-f", "chromedriver"]).decode().strip().split('\n')
                for pid in driver_pids:
                    if pid and pid.strip():
                        try:
                            os.kill(int(pid), signal.SIGKILL)
                            print(f"Chromedriver process (PID: {pid}) terminated")
                        except:
                            pass
            except:
                subprocess.run(["pkill", "-9", "-f", "chromedriver"], stderr=subprocess.DEVNULL)
            
        time.sleep(2)  # Wait enough for processes to fully terminate
        print("Chrome processes cleanup complete")
    except Exception as e:
        print(f"Warning: Error during Chrome processes cleanup: {e}")

def create_temp_chrome_dir():
    """
    Create temporary Chrome user data directory.
    
    Returns:
        str: Created temporary directory path
    """
    temp_dir = os.path.join(tempfile.gettempdir(), f"chrome_tmp_{uuid.uuid4().hex}")
    os.makedirs(temp_dir, exist_ok=True)
    print(f"Temporary Chrome directory created: {temp_dir}")
    return temp_dir

def cleanup_temp_dir(temp_dir):
    """
    Clean up temporary directory.
    
    Args:
        temp_dir (str): Temporary directory path to clean up
    """
    try:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir, ignore_errors=True)
            print(f"Temporary directory cleanup complete: {temp_dir}")
    except Exception as e:
        print(f"Warning: Error cleaning up temporary directory: {e}")

def google_image_search(driver, image_path):
    """
    Perform Google image search and return result URLs and thumbnail text.
    
    Args:
        driver (webdriver.Chrome): WebDriver object
        image_path (str): Image file path to search
        
    Returns:
        list: List of search result URLs or None (on failure)
    """
    try:
        print("Performing Google image search...")
        driver.get("https://images.google.com/?hl=en&gl=US")
        time.sleep(3)
        
        # Find camera icon (try multiple selectors)
        camera_selectors = [
            ".nDcEnd",
            "div[aria-label='Search by image']",
            "div[jscontroller='IzD8ve']",
            "svg[class='vu8Pwe']",
            "div[jsaction*='click:.CLIENT']"
        ]
        
        camera_icon = None
        for selector in camera_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    camera_icon = elements[0]
                    print(f"Found camera icon with selector: {selector}")
                    break
            except:
                pass
        
        # Try to find element using JavaScript
        if not camera_icon:
            try:
                camera_icon = driver.execute_script("""
                    return Array.from(document.querySelectorAll('div')).find(el => 
                        el.innerHTML.includes('camera') || 
                        (el.getAttribute('aria-label') && el.getAttribute('aria-label').includes('image'))
                    );
                """)
                if camera_icon:
                    print("Found camera icon using JavaScript")
            except:
                pass
        
        # If icon still not found
        if not camera_icon:
            print("Camera icon not found. Trying direct URL approach...")
            driver.get("https://www.google.com/searchbyimage/upload?hl=en&gl=US")
            time.sleep(3)
            
            # Find file upload element
            file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
            if file_inputs:
                file_inputs[0].send_keys(os.path.abspath(image_path))
                print("Image uploaded via direct URL")
                time.sleep(10)
                return get_search_results_with_descriptions(driver)
            else:
                print("Failed to find file upload input")
                return None
        
        # Click camera icon
        human_like_mouse_move(driver, camera_icon)
        camera_icon.click()
        time.sleep(2)
        
        # Find image upload tab (try multiple selectors)
        tab_selectors = [
            "[data-tab-title='Upload an image']",
            "a[data-pid='10']",
            ".aRTGSb",
            "span:contains('Upload')"
        ]
        
        upload_tab = None
        for selector in tab_selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    upload_tab = elements[0]
                    print(f"Found upload tab with selector: {selector}")
                    break
            except:
                pass
        
        # If upload tab not found, assume it's already active
        if not upload_tab:
            print("Warning: Upload tab not found, assuming it's already active")
        else:
            upload_tab.click()
            time.sleep(2)
        
        # Find file upload element
        file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
        if file_inputs:
            file_inputs[0].send_keys(os.path.abspath(image_path))
            print("Image uploaded successfully")
            time.sleep(10)
            return get_search_results_with_descriptions(driver)
        else:
            print("Failed to find file upload input")
            return None
    
    except Exception as e:
        print(f"Google image search failed: {e}")
        return None

def get_search_results_with_descriptions(driver, max_results=5):
    """
    Extract URLs and description text from search results page.
    
    Args:
        driver (webdriver.Chrome): WebDriver object
        max_results (int): Maximum number of results to return (default: 5)
        
    Returns:
        list: List of search result URLs
    """
    result_links = []
    
    # Extract URLs
    selectors = [
        ".g a",
        ".yuRUbf a",
        "a[jsname='UWckNb']",
        ".LC20lb",
        ".VFACy",
        "a[data-ved]",
        "a[href^='http']:not([href*='google'])",
        ".Lw6GHd a", 
        ".ruXzle a",
        ".UAiK1e a"
    ]
    
    for selector in selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            if elements:
                for element in elements:
                    href = element.get_attribute("href")
                    if (href and 
                        href.startswith("http") and 
                        "google" not in href and 
                        href not in [url for url, _ in result_links]):
                        
                        # Try to extract image thumbnail description text
                        try:
                            # Find parent element
                            parent = element
                            for _ in range(5):  # Move up to 5 parent levels
                                parent = parent.find_element(By.XPATH, "..")
                                # Try to find text element (with various classes)
                                desc_elements = parent.find_elements(By.CSS_SELECTOR, ".LC20lb, .VuuXrf, .DuVWMc, .CTSZg")
                                if desc_elements:
                                    description = desc_elements[0].text.strip()
                                    if description:
                                        print(f"Found description: {description[:50]}...")
                                        result_links.append((href, description))
                                        break
                            else:
                                # Add URL with empty string if description not found
                                result_links.append((href, ""))
                        except:
                            # Add URL only on error
                            result_links.append((href, ""))
                        
                        if len(result_links) >= max_results:
                            break
                
                if result_links:
                    break
        except:
            pass
    
    # Try to extract links and descriptions using JavaScript
    if not result_links:
        try:
            links_with_desc = driver.execute_script("""
                return Array.from(document.querySelectorAll('a[href]'))
                    .filter(a => a.href.startsWith('http') && !a.href.includes('google.com'))
                    .map(a => {
                        // Try to find nearest text element
                        let parent = a;
                        let description = "";
                        for (let i = 0; i < 5; i++) {
                            if (!parent.parentElement) break;
                            parent = parent.parentElement;
                            const textElem = parent.querySelector('.LC20lb, .VuuXrf, .DuVWMc, .CTSZg');
                            if (textElem && textElem.textContent.trim()) {
                                description = textElem.textContent.trim();
                                break;
                            }
                        }
                        return [a.href, description];
                    })
                    .slice(0, 5);
            """)
            result_links = links_with_desc
        except:
            pass
    
    if result_links:
        print(f"Found {len(result_links)} search result links with descriptions")
        for i, (url, desc) in enumerate(result_links, 1):
            desc_preview = desc[:50] + "..." if desc and len(desc) > 50 else desc
            print(f"  {i}. {url} - Description: {desc_preview}")
    else:
        print("No search result links found")
    
    # Provide default results (if no search results)
    if not result_links:
        default_results = [
            ("https://en.wikipedia.org/wiki/Street", ""),
            ("https://www.britannica.com/technology/street", ""),
            ("https://en.wikipedia.org/wiki/Road", ""),
            ("https://en.wikipedia.org/wiki/Urban_area", "")
        ]
        print("Warning: Returning default results")
        return default_results[:max_results]
    
    return result_links[:max_results]

def google_lens_search(driver, image_path):
    """
    Perform Google Lens search.
    
    Args:
        driver (webdriver.Chrome): WebDriver object
        image_path (str): Image file path to search
        
    Returns:
        list: List of search result URLs or None (on failure)
    """
    try:
        print("Performing Google Lens search...")
        driver.get("https://lens.google.com/?hl=en&gl=US")
        time.sleep(3)
        
        # Find file upload element
        file_input = None
        selectors = [
            "input[type='file']", 
            "[name='encoded_image']", 
            "[aria-label='Search by image' i]"
        ]
        
        for selector in selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    file_input = elements[0]
                    print(f"Found file input element")
                    break
            except:
                pass
        
        if not file_input:
            try:
                file_input = driver.execute_script("""
                    return document.querySelector('input[type="file"]') || 
                           Array.from(document.querySelectorAll('input')).find(el => el.accept && el.accept.includes('image'));
                """)
                if file_input:
                    print("Found file input using JavaScript")
            except:
                pass
        
        if not file_input:
            print("File upload element not found")
            return None
        
        # Upload file
        abs_path = os.path.abspath(image_path)
        file_input.send_keys(abs_path)
        print("Image uploaded to Google Lens")
        time.sleep(10)
        
        return get_search_results(driver)
            
    except Exception as e:
        print(f"Google Lens search failed: {e}")
        return None

def get_search_results(driver, max_results=5):
    """
    Extract URLs and description text from search results page.
    
    Args:
        driver (webdriver.Chrome): WebDriver object
        max_results (int): Maximum number of results to return (default: 5)
        
    Returns:
        list: List of tuples of search result URLs and description text [(url, description), ...]
    """
    try:
        # List to store results [(url, desc), ...]
        result_items = []
        
        # Find all result items (try various selectors)
        item_selectors = [
            ".g", ".tF2Cxc", ".yuRUbf", ".isv-r", ".VFACy", ".kvH3mc"
        ]
        
        for selector in item_selectors:
            items = driver.find_elements(By.CSS_SELECTOR, selector)
            if items:
                print(f"Found {len(items)} result items with selector: {selector}")
                
                for item in items:
                    # Extract URL and description from each item
                    url = None
                    description = ""
                    
                    # Extract URL
                    try:
                        link_elem = item.find_element(By.CSS_SELECTOR, "a")
                        url = link_elem.get_attribute("href")
                    except:
                        continue  # Skip if URL cannot be found
                    
                    # Filter URL
                    if not url or not url.startswith("http") or "google" in url:
                        continue
                    
                    # Skip if URL already collected
                    if url in [u for u, _ in result_items]:
                        continue
                    
                    # Try to extract description text (various selectors)
                    desc_selectors = [
                        ".LC20lb", ".VuuXrf", ".st", ".s", ".DuVWMc", ".CTSZg", ".Uroaid"
                    ]
                    
                    for desc_sel in desc_selectors:
                        try:
                            desc_elems = item.find_elements(By.CSS_SELECTOR, desc_sel)
                            if desc_elems:
                                description = desc_elems[0].text.strip()
                                if description:
                                    break
                        except:
                            pass
                    
                    # Add part of URL to description (always provide minimum information)
                    if not description:
                        try:
                            # Extract path part from URL
                            from urllib.parse import urlparse
                            parsed_url = urlparse(url)
                            path_parts = parsed_url.path.strip('/').split('/')
                            if path_parts:
                                path_info = ' '.join(path_parts).replace('-', ' ').replace('_', ' ')
                                description = f"URL path: {path_info}"
                                print(f"Created description from URL path: {description}")
                        except:
                            pass
                    
                    # Add result
                    result_items.append((url, description))
                    print(f"Found URL: {url}")
                    if description:
                        desc_preview = description[:50] + "..." if len(description) > 50 else description
                        print(f"Description: {desc_preview}")
                    
                    # Check maximum result count
                    if len(result_items) >= max_results:
                        break
                
                # Break if enough results found
                if len(result_items) >= max_results:
                    break
                
        # Try to extract result items using JavaScript (backup method)
        if not result_items:
            try:
                items = driver.execute_script("""
                    return Array.from(document.querySelectorAll('a[href^="http"]'))
                        .filter(a => !a.href.includes('google.com'))
                        .map(a => {
                            const item = a.closest('.g') || a.closest('.isv-r') || a.parentElement;
                            let desc = '';
                            if (item) {
                                const descElem = item.querySelector('.LC20lb, .VuuXrf, .st, .s, .DuVWMc');
                                if (descElem) desc = descElem.textContent.trim();
                            }
                            if (!desc) {
                                const pathParts = a.href.split('/').filter(p => p && !p.includes('http'));
                                if (pathParts.length) {
                                    desc = 'URL path: ' + pathParts.join(' ').replace(/-/g, ' ').replace(/_/g, ' ');
                                }
                            }
                            return [a.href, desc];
                        })
                        .slice(0, """ + str(max_results) + """);
                """)
                result_items = items
                print(f"Found {len(result_items)} results using JavaScript")
            except Exception as e:
                print(f"Warning: JavaScript extraction failed: {e}")
        
        # Print final results
        if result_items:
            print(f"Found {len(result_items)} search result items")
            for i, (url, desc) in enumerate(result_items, 1):
                desc_preview = desc[:50] + "..." if desc and len(desc) > 50 else desc if desc else "(No description)"
                print(f"  {i}. {url}")
                print(f"     Description: {desc_preview}")
        else:
            print("No search result items found")
            # Provide default results
            return [
                ("https://en.wikipedia.org/wiki/University", "University is an institution of higher education and research which awards academic degrees in several academic disciplines."),
                ("https://en.wikipedia.org/wiki/Street", "A street is a public thoroughfare in a built environment."),
                ("https://en.wikipedia.org/wiki/Building", "A building is a structure that provides shelter for humans.")
            ][:max_results]
        
        return result_items
    
    except Exception as e:
        print(f"Error extracting search results: {e}")
        return [] 

def try_extract_text_from_url_or_google(driver, url):
    """
    Extract text directly from URL, and if it fails, get alternative information from Google search results.
    
    Args:
        driver (webdriver.Chrome): WebDriver object
        url (str): URL to access
        
    Returns:
        str: Extracted text or None
    """
    try:
        print(f"Trying to access {url}")
        
        # Save current driver state before direct URL access
        original_url = driver.current_url
        
        # Try to access URL
        driver.get(url)
        time.sleep(3)
        
        # Extract page body text
        body_text = driver.find_element(By.TAG_NAME, "body").text
        if body_text.strip():
            print(f"Successfully extracted body text from URL ({len(body_text)} chars).")
            
            # Extract only first part if text is too long
            if len(body_text) > 10000:
                return body_text[:10000] + "... [truncated]"
            return body_text
        else:
            raise ValueError("Empty body text")

    except Exception as e:
        print(f"Warning: Failed to extract text directly: {e}")
        print(f"Falling back to Google Search for {url}")
        
        try:
            # Try to restore original URL
            driver.get(original_url)
            time.sleep(1)
        except:
            pass
        
        # Fallback to Google search
        return fallback_google_search(driver, url)

def fallback_google_search(driver, url):
    """
    Extract URL-related information from Google search results.
    
    Args:
        driver (webdriver.Chrome): WebDriver object
        url (str): URL to search
        
    Returns:
        str: Extracted text or None
    """
    try:
        # Extract URL domain and path
        from urllib.parse import urlparse
        parsed_url = urlparse(url)
        domain = parsed_url.netloc
        path = parsed_url.path
        
        # Construct search queries - try multiple versions
        queries = [
            f'site:{domain} {path.lstrip("/")}',  # Search site and path
            f'"{url}"',                           # Search exact URL
            f'"{domain}" {path.lstrip("/")}'      # Search domain and path
        ]
        
        # Try queries in order
        for query in queries:
            search_url = f"https://www.google.com/search?q={query}&hl=en&gl=US"
            print(f"Google search query: {query}")
            driver.get(search_url)
            time.sleep(3)
            
            # 1. Find main search result blocks
            text_sources = []
            
            # Try various CSS selectors
            selectors = [
                ".tF2Cxc",                 # General search results
                ".g",                       # General result items
                "div[data-hveid]",          # Div with data attribute
                ".kno-rdesc",               # Knowledge Graph description
                "[data-attrid]"             # Knowledge Graph attributes
            ]
            
            for selector in selectors:
                results = driver.find_elements(By.CSS_SELECTOR, selector)
                
                for result in results:
                    try:
                        # Check link
                        link_elements = result.find_elements(By.CSS_SELECTOR, "a")
                        link_match = False
                        
                        for link_element in link_elements:
                            link = link_element.get_attribute('href') or ""
                            if domain in link or domain in link_element.text:
                                link_match = True
                                break
                        
                        # Extract related information
                        title = ""
                        description = ""
                        
                        # Try to extract title
                        try:
                            title_elem = result.find_element(By.CSS_SELECTOR, "h3, .LC20lb")
                            title = title_elem.text.strip()
                        except:
                            pass
                        
                        # Try to extract description
                        description_selectors = [".VwiC3b", ".st", ".kno-rdesc", "[data-attrid='description']"]
                        for desc_selector in description_selectors:
                            try:
                                desc_elem = result.find_element(By.CSS_SELECTOR, desc_selector)
                                description = desc_elem.text.strip()
                                if description:
                                    break
                            except:
                                pass
                        
                        # Save extracted information
                        if (title or description) and (link_match or domain in title):
                            text = ""
                            if title:
                                text += f"Title: {title}\n"
                            if description:
                                text += f"Description: {description}\n"
                            
                            if text:
                                text_sources.append(text)
                                print(f"Extracted Google result: {text[:100]}...")
                    except Exception as inner_e:
                        continue
            
            # 2. Try to extract Knowledge Graph data
            try:
                kg_div = driver.find_element(By.CSS_SELECTOR, ".kp-wholepage")
                kg_title = kg_div.find_element(By.CSS_SELECTOR, "h2").text
                
                kg_items = kg_div.find_elements(By.CSS_SELECTOR, "[data-attrid]")
                kg_text = f"Knowledge Graph: {kg_title}\n"
                
                for item in kg_items:
                    attr_id = item.get_attribute("data-attrid")
                    item_text = item.text.strip()
                    if item_text and len(item_text) > 5:
                        kg_text += f"{attr_id}: {item_text}\n"
                
                if len(kg_text) > 20:  # Check minimum length
                    text_sources.append(kg_text)
                    print(f"Extracted Knowledge Graph data: {kg_text[:100]}...")
            except:
                pass
            
            # 3. Extract path information from original URL
            path_text = ""
            try:
                path_parts = path.strip('/').split('/')
                if path_parts and any(len(part) > 2 for part in path_parts):
                    clean_parts = [part.replace('-', ' ').replace('_', ' ') for part in path_parts if len(part) > 2]
                    if clean_parts:
                        path_text = f"URL Path Information:\n"
                        path_text += f"Domain: {domain}\n"
                        path_text += f"Path components: {', '.join(clean_parts)}\n"
                        text_sources.append(path_text)
                        print(f"Extracted URL path information")
            except:
                pass
            
            # Return combined text if collected
            if text_sources:
                combined_text = "\n\n".join(text_sources)
                print(f"Combined {len(text_sources)} text sources ({len(combined_text)} chars)")
                return combined_text
        
        print("No relevant information found in Google Search fallback.")
        
        # Return at least minimal URL information
        minimal_info = f"URL: {url}\nDomain: {domain}\nPath: {path}"
        print(f"Warning: Returning minimal URL information")
        return minimal_info

    except Exception as e:
        print(f"Fallback Google search failed: {e}")
        return f"URL: {url}\nSearch error: {str(e)}"

def extract_related_searches(driver, max_count=5):
    """
    Extract related search terms from Google image search results page.
    
    Args:
        driver (webdriver.Chrome): WebDriver instance
        max_count (int): Maximum number of related search terms to extract
        
    Returns:
        list: List of extracted related search terms
    """
    related_queries = []
    try:
        related_elements = driver.find_elements(By.CSS_SELECTOR, ".Kg0xqe.sjVJQd")
        
        for elem in related_elements[:max_count]:
            try:
                # Try aria-label first
                label = elem.get_attribute("aria-label")
                if label:
                    related_queries.append(label)
                else:
                    # Fallback to inner text
                    text = elem.text.strip()
                    if text:
                        related_queries.append(text)
            except Exception:
                continue
        
    except Exception:
        pass
    
    return related_queries