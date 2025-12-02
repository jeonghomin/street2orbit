"""
Utility module for extracting text from web pages
"""

import requests
from bs4 import BeautifulSoup
import re
import time
import urllib.parse
import signal
from contextlib import contextmanager

# Context manager for timeout handling
@contextmanager
def time_limit(seconds):
    def signal_handler(signum, frame):
        raise TimeoutError(f"Processing time exceeded {seconds} seconds.")
    
    # Works only on UNIX systems
    try:
        signal.signal(signal.SIGALRM, signal_handler)
        signal.alarm(seconds)
        try:
            yield
        finally:
            signal.alarm(0)
    except (ValueError, AttributeError):
        # Windows or environments that don't support signal
        # Proceed without timeout
        yield

def extract_text_from_url(url, max_chars=2000, timeout=30):
    """
    Extract text content from URL.
    
    Args:
        url (str): Web page URL to extract text from
        max_chars (int): Maximum number of characters to extract (default: 2000)
        timeout (int): Maximum processing time in seconds (default: 30)
        
    Returns:
        str: Extracted text or error message
    """
    try:
        # Handle PDF files
        if url.lower().endswith('.pdf'):
            return extract_from_pdf(url, max_chars)
        
        # Execute with timeout context
        with time_limit(timeout):
            # Set request headers - English/US language settings
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'DNT': '1',
                'Sec-CH-UA': '"Google Chrome";v="119", "Chromium";v="119", "Not?A_Brand";v="24"',
                'Sec-CH-UA-Mobile': '?0',
                'Sec-CH-UA-Platform': '"Windows"',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'Upgrade-Insecure-Requests': '1',
                'Connection': 'keep-alive',
                'Cache-Control': 'max-age=0',
            }
            
            # Set cookies: English/US settings
            cookies = {
                'CONSENT': 'YES+cb',
                'PREF': 'hl=en&gl=US',
                'NID': 'consent=YES'
            }
            
            # Get content from URL (with cookies)
            session = requests.Session()
            response = session.get(
                url, 
                headers=headers, 
                cookies=cookies,
                timeout=10
            )
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Site-specific parsing
            if "wikipedia.org" in url:
                # If redirected to Korean Wikipedia, retry with English version
                if "ko.wikipedia.org" in response.url:
                    en_url = url.replace("ko.wikipedia.org", "en.wikipedia.org")
                    return extract_text_from_url(en_url, max_chars)
                return extract_from_wikipedia(soup, max_chars)
            elif "britannica.com" in url:
                return extract_from_britannica(soup, max_chars)
            else:
                result = extract_general_content(soup, max_chars)
                return result
            
    except TimeoutError as e:
        return f"Text extraction failed: timeout ({timeout}s)"
    except requests.exceptions.RequestException as e:
        return f"Text extraction failed: request error"
    except Exception as e:
        return f"Text extraction failed: {e}"

def extract_from_pdf(url, max_chars):
    """
    Extract text from PDF URL (provides only basic metadata).
    
    Args:
        url (str): PDF file URL
        max_chars (int): Maximum number of characters to extract
        
    Returns:
        str: PDF information or error message
    """
    try:
        # Extract PDF file name
        file_name = url.split('/')[-1]
        
        # Extract host domain
        parsed_url = urllib.parse.urlparse(url)
        domain = parsed_url.netloc
        
        # Generate PDF metadata
        pdf_info = f"""
PDF Document: {file_name}
Source: {domain}
URL: {url}

[PDF file content cannot be directly extracted. This PDF may contain:
 - Academic papers
 - Technical documents
 - Reports
 - Manuals
 - Presentations]

This PDF is located at {parsed_url.path} and is content from the domain ({domain}).
"""
        return pdf_info[:max_chars]
        
    except Exception as e:
        return f"PDF file information extraction failed: {e}"

def extract_from_wikipedia(soup, max_chars):
    """
    Extract text from Wikipedia page.
    
    Args:
        soup (BeautifulSoup): Parsed BeautifulSoup object
        max_chars (int): Maximum number of characters to extract
        
    Returns:
        str: Extracted text
    """
    try:
        # Extract title
        title = soup.find('h1', {'id': 'firstHeading'}).text.strip()
        
        # Extract body (first few paragraphs)
        content_div = soup.find('div', {'id': 'mw-content-text'})
        paragraphs = content_div.find_all('p', recursive=False)
        
        # Combine paragraph content
        content = f"Wikipedia: {title}\n\n"
        char_count = len(content)
        
        for para in paragraphs:
            para_text = para.get_text().strip()
            # Remove reference numbers in brackets
            para_text = re.sub(r'\[\d+\]', '', para_text)
            
            if char_count + len(para_text) > max_chars:
                # Stop when max characters reached
                content += para_text[:max_chars-char_count] + "...(content truncated)"
                break
                
            if para_text:  # Exclude empty paragraphs
                content += para_text + "\n\n"
                char_count += len(para_text) + 2
                
        return content.strip()
    except Exception as e:
        # Fallback to general method
        return extract_general_content(soup, max_chars)

def extract_from_britannica(soup, max_chars):
    """
    Extract text from Britannica page.
    
    Args:
        soup (BeautifulSoup): Parsed BeautifulSoup object
        max_chars (int): Maximum number of characters to extract
        
    Returns:
        str: Extracted text
    """
    try:
        # Extract title
        title = soup.find('h1', {'class': 'document-title'}).text.strip()
        
        # Extract body
        content_div = soup.find('div', {'class': 'topic-content'})
        paragraphs = content_div.find_all('p')
        
        # Combine paragraph content
        content = f"Britannica: {title}\n\n"
        char_count = len(content)
        
        for para in paragraphs:
            para_text = para.get_text().strip()
            
            if char_count + len(para_text) > max_chars:
                # Stop when max characters reached
                content += para_text[:max_chars-char_count] + "...(content truncated)"
                break
                
            if para_text:  # Exclude empty paragraphs
                content += para_text + "\n\n"
                char_count += len(para_text) + 2
                
        return content.strip()
    except Exception as e:
        # Fallback to general method
        return extract_general_content(soup, max_chars)

def extract_general_content(soup, max_chars):
    """
    Extract text from general web page.
    
    Args:
        soup (BeautifulSoup): Parsed BeautifulSoup object
        max_chars (int): Maximum number of characters to extract
        
    Returns:
        str: Extracted text
    """
    try:
        # Extract title
        title = soup.title.string if soup.title else "No title"
        
        # Remove unnecessary elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
            tag.decompose()
            
        # Try to extract text from body
        main_content = None
        
        # Possible main content area selectors
        main_selectors = ['main', 'article', '#content', '.content', '#main', '.main', 
                          '.post-content', '.entry-content', '#article', '.article']
        
        for selector in main_selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
                
        # Use entire body if main content not found
        if not main_content:
            main_content = soup.body
            
        # Extract paragraphs
        paragraphs = main_content.find_all('p') if main_content else []
        
        # Combine paragraph content
        content = f"{title}\n\n"
        char_count = len(content)
        
        for para in paragraphs:
            para_text = para.get_text().strip()
            
            if char_count + len(para_text) > max_chars:
                content += para_text[:max_chars-char_count] + "...(content truncated)"
                break
                
            if para_text and len(para_text) > 50:  # Exclude short paragraphs
                content += para_text + "\n\n"
                char_count += len(para_text) + 2
                
        # Include h1, h2, h3 tags if not enough content extracted
        if char_count < 500:
            headings = main_content.find_all(['h1', 'h2', 'h3']) if main_content else []
            heading_text = "\n".join([h.get_text().strip() for h in headings if h.get_text().strip()])
            
            if heading_text:
                content += "\nMain headings:\n" + heading_text
        
        return content.strip()
    except Exception as e:
        return f"Text extraction failed from webpage '{title}': {e}"

def extract_text_from_urls(urls, max_urls=5, per_url_timeout=30):
    """
    Extract text from multiple URLs and return only successful results.
    
    Args:
        urls (list): List of URLs to extract text from
        max_urls (int): Maximum number of URLs to process (default: 5)
        per_url_timeout (int): Maximum processing time per URL in seconds (default: 30)
        
    Returns:
        list: List of (extracted text, URL) tuples
    """
    # Limit number of URLs
    urls = urls[:max_urls]
    
    # Result storage list
    results = []
    
    # Try to extract text from each URL
    for i, url in enumerate(urls, 1):
        try:
            # Process each URL with timeout
            start_time = time.time()
            text = extract_text_from_url(url, timeout=per_url_timeout)
            
            # Skip if extraction failed
            if text.startswith("Text extraction failed"):
                continue
                
            # Save result
            results.append((text, url))
            
            # Processing interval (to prevent server overload)
            time.sleep(1)
            
        except Exception as e:
            continue
    
    return results 