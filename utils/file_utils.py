"""
File I/O utility functions
"""

import os
import json
import datetime
import tempfile
import shutil
import uuid

def save_description_text(image_path, extracted_texts):
    """
    Save extracted text results based on image path.
    
    Args:
        image_path (str): Image file path
        extracted_texts (list): List of tuples of extracted text and URL
    """
    # Extract folder name from image path
    folder_name = os.path.basename(os.path.dirname(image_path))
    
    # Create save directory
    save_dir = os.path.join('/home/mjh/selenium/results', folder_name, "descriptions")
    os.makedirs(save_dir, exist_ok=True)
    
    # Save each extracted text as a file
    for i, (text, url) in enumerate(extracted_texts, 1):
        # Generate filename
        file_path = os.path.join(save_dir, f"description_{i}.txt")
        
        # Save file
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(f"Source URL: {url}\n\n")
            f.write(text)
    
    print(f"Total {len(extracted_texts)} description texts saved to {save_dir}")

def save_results_to_file(extracted_texts, location, image_path=None, additional_info=None):
    """
    Save extracted texts and inferred location information as a JSON file.
    
    Args:
        extracted_texts (list): List of tuples of extracted text and URL
        location (str): Inferred location information
        image_path (str, optional): Image file path. If specified, save by folder
        additional_info (dict, optional): Additional information (coordinates, map image path, etc.)
        
    Returns:
        str: Saved file path
    """
    # Extract folder name (if image path is given)
    folder_name = None
    if image_path:
        folder_name = os.path.basename(os.path.dirname(image_path))
    
    results = {
        "image_path": image_path,
        "folder_name": folder_name,
        "location": location,
        "extracted_texts": [
            {
                "text": text[:300] + "..." if len(text) > 300 else text,  # Text summary for preview
                "source_url": url
            }
            for text, url in extracted_texts
        ],
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Merge if additional info exists
    if additional_info and isinstance(additional_info, dict):
       
        if "coordinates" in additional_info and additional_info["coordinates"]:
            lat, lng = additional_info["coordinates"]
            results["coordinates"] = {
                "latitude": lat,
                "longitude": lng
            }
        
     
        if "formatted_address" in additional_info and additional_info["formatted_address"]:
            results["formatted_address"] = additional_info["formatted_address"]
        
        
        if "map_image" in additional_info and additional_info["map_image"]:
            results["map_image_path"] = additional_info["map_image"]
            
        
        for key, value in additional_info.items():
            if key not in ["coordinates", "formatted_address", "map_image", "extracted_texts", "location", "image_path", "folder_name", "timestamp"]:
                results[key] = value
    
    
    results_dir = '/home/mjh/selenium/results'
    os.makedirs(results_dir, exist_ok=True)
    
    
    if folder_name:
        folder_results_dir = os.path.join(results_dir, folder_name)
        os.makedirs(folder_results_dir, exist_ok=True)
        
        
        filename = f"location_results.json"
        file_path = os.path.join(folder_results_dir, filename)
    else:
        
        filename = f"search_results_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        file_path = os.path.join(results_dir, filename)
    
   
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    return file_path 