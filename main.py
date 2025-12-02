"""
Main script for location inference from street view images
"""

import os
import sys
import traceback

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.config import *
from utils.location_inference import extract_location_with_llm
from utils.text_extractor import extract_text_from_url
from utils.coord2image import save_map_for_location
from utils.selenium_utils import (
    initialize_chrome_driver,
    create_temp_chrome_dir,
    cleanup_chrome_processes,
    google_image_search,
    google_lens_search,
    extract_related_searches,
    cleanup_temp_dir
)
from utils.file_utils import save_results_to_file
from utils.location_inference import process_location

def main():
    """Main execution function"""
    temp_dir = create_temp_chrome_dir()
    cleanup_chrome_processes()
    
    try:
        import argparse
        parser = argparse.ArgumentParser(description='Process street view images for location inference.')
        parser.add_argument('--reprocess-missing', action='store_true', 
                          help='Reprocess only images without map files')
        args = parser.parse_args()
        
        if not os.path.exists(INPUT_FOLDER):
            print(f"Error: Folder {INPUT_FOLDER} does not exist.")
            sys.exit(1)
        
        # Get subdirectories
        subdirs = [d for d in os.listdir(INPUT_FOLDER) 
                  if os.path.isdir(os.path.join(INPUT_FOLDER, d))]
        
        if not subdirs:
            print(f"Error: No subdirectories found in {INPUT_FOLDER}.")
            sys.exit(1)
        
        # Filter directories if reprocessing
        if args.reprocess_missing:
            dirs_to_process = []
            for folder in subdirs:
                result_dir = os.path.join(OUTPUT_BASE, folder)
                map_file = os.path.join(result_dir, MAP_FILENAME)
                if not os.path.exists(result_dir) or not os.path.exists(map_file):
                    dirs_to_process.append(folder)
            selected_dirs = dirs_to_process
            print(f"Reprocessing mode: {len(selected_dirs)} folders without {MAP_FILENAME}")
        else:
            selected_dirs = subdirs
        
        print(f"Processing {len(selected_dirs)} folders")
        
        os.makedirs(OUTPUT_BASE, exist_ok=True)
        all_results = {}
        
        # Initialize Chrome WebDriver
        driver = initialize_chrome_driver(temp_dir)
        
        # Process each folder
        for i, subdir in enumerate(selected_dirs, 1):
            folder_path = os.path.join(INPUT_FOLDER, subdir)
            image_path = os.path.join(folder_path, TARGET_IMAGE)
            
            if not os.path.exists(image_path):
                print(f"Warning: {TARGET_IMAGE} not found in {subdir}. Skipping.")
                continue
            
            print(f"\nProcessing folder {i}/{len(selected_dirs)}: {subdir}")
            
            # Collect data from image
            all_related_terms = set()
            all_extracted_texts = []
            
            # Google image search
            search_results = google_image_search(driver, image_path)
            related_terms = extract_related_searches(driver, max_count=MAX_RELATED_TERMS)
            if related_terms:
                all_related_terms.update(related_terms)
            
            # Try Google Lens if image search failed
            if not search_results:
                search_results = google_lens_search(driver, image_path)
            
            # Extract text from search results
            if search_results:
                urls = [url for url, _ in search_results]
                prioritized_urls = []
                
                # Prioritize Wikipedia/Wikidata URLs
                for url in urls:
                    if "wikidata.org" in url.lower() or "wikipedia.org" in url.lower():
                        prioritized_urls.append(url)
                for url in urls:
                    if url not in prioritized_urls:
                        prioritized_urls.append(url)
                
                # Extract text from URLs
                processed_count = 0
                for url_index, url in enumerate(prioritized_urls[:MAX_URLS_PER_IMAGE], 1):
                    try:
                        extracted_text = extract_text_from_url(url, timeout=TEXT_EXTRACTION_TIMEOUT)
                        if not extracted_text.startswith("Text Extraction Failed") and not extracted_text.startswith("Text extraction failed"):
                            all_extracted_texts.append((extracted_text, url))
                            processed_count += 1
                            if processed_count >= MIN_TEXT_EXTRACTION:
                                break
                    except Exception as e:
                        continue
            
            if not all_extracted_texts:
                print(f"Warning: No extracted texts found for {subdir}. Skipping.")
                continue
            
            all_related_terms = list(all_related_terms)
            
            # Save related search terms
            if all_related_terms:
                related_dir = os.path.join(OUTPUT_BASE, subdir)
                os.makedirs(related_dir, exist_ok=True)
                related_file = os.path.join(related_dir, "related_searches.txt")
                with open(related_file, "w", encoding="utf-8") as f:
                    f.write("\n".join(all_related_terms))
            
            # Location inference and map generation
            print(f"Running LLM inference...")
            location = extract_location_with_llm(all_extracted_texts, image_path, all_related_terms)
            
            print(f"Processing location to map...")
            location_info = process_location(location, image_path, is_workshop=False, related_terms=all_related_terms)
            
            # Save results
            result_file = save_results_to_file(
                all_extracted_texts, 
                location, 
                image_path,
                additional_info=location_info
            )
            
            all_results[subdir] = {
                "image_path": image_path,
                "inferred_location": location,
                "coordinates": location_info.get("coordinates"),
                "map_image": location_info.get("map_image")
            }
            
            print(f"[{subdir}] Complete: {location}")
        
        # Close WebDriver
        try:
            driver.quit()
        except:
            pass
        
        # Print summary
        print("\n========== FINAL RESULTS ==========")
        for item_id, info in all_results.items():
            loc_str = info['inferred_location']
            coord_str = f" ({info['coordinates'][0]}, {info['coordinates'][1]})" if info.get('coordinates') else ""
            map_str = " [Map: OK]" if info.get('map_image') else ""
            print(f"[{item_id}]: {loc_str}{coord_str}{map_str}")
        
    except Exception as e:
        print(f"Error occurred: {e}")
        traceback.print_exc()
    finally:
        cleanup_temp_dir(temp_dir)

if __name__ == "__main__":
    main()

