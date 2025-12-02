"""
Location inference using LLM and coordinate conversion
"""

import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config import LLM_MODEL, LLM_TIMEOUT, OUTPUT_BASE, MAP_FILENAME
from utils.llama import query_ollama
from utils.location2coord import get_coordinates_with_retry, get_coordinates_googlemaps
from utils.coord2image import save_map_for_location

def extract_location_with_llm(extracted_texts, image_path=None, related_terms=None):
    """
    Extract location information using LLM.
    
    Args:
        extracted_texts: List of (text, url) tuples
        image_path: Path to image file
        related_terms: List of related search terms
        
    Returns:
        str: Extracted location name
    """
    if not extracted_texts:
        return "No extracted texts available for location inference"
    
    # Combine all texts
    all_text = "\n\n".join([text for text, _ in extracted_texts])
    
    # Build prompt
    prompt_parts = [
        "You are an information extraction model. Extract the **most specific physical location** from the text.",
        "",
        "Priority:",
        "1. Full address (e.g. \"1650 SW Pioneer Place, Corvallis, OR\")",
        "2. Building/department name with university (e.g. \"Community Hall, Oregon State University\")",
        "3. University name only",
        "",
        "**Always prioritize specific building or department names over university names.**",
        "Output only a **single line** containing the result, enclosed in double quotes.",
    ]
    
    if related_terms:
        prompt_parts.append("")
        prompt_parts.append("IMPORTANT: Related search terms:")
        for term in related_terms:
            prompt_parts.append(f"- {term}")
        prompt_parts.append("If these terms match a specific location, prioritize them.")
    
    prompt_parts.extend([
        "",
        "---",
        "TEXT:",
        all_text[:4000],
        "---",
        "",
        "Examples:",
        "- \"1650 SW Pioneer Place, Corvallis, OR\"",
        "- \"Community Hall, Oregon State University\"",
        "",
        "Your answer:"
    ])
    
    prompt = "\n".join(prompt_parts)
    
    try:
        response = query_ollama(prompt, model=LLM_MODEL, timeout=LLM_TIMEOUT)
        
        if response.startswith("ERROR:"):
            return f"Failed to query LLM: {response[6:].strip()}"
        
        location = response.strip().split('\n')[0].strip()
        location = location.strip('"\'`*_ ')
        location = re.sub(r'\([^)]*\)', '', location).strip()
        
        return location if location and len(location) >= 3 else "Unknown location"
        
    except Exception as e:
        return f"Failed to infer location: {e}"

def process_location(location, image_path, is_workshop=False, related_terms=None):
    """
    Convert location to coordinates and generate map image.
    
    Args:
        location: Inferred location name
        image_path: Path to original image
        is_workshop: Workshop mode flag
        related_terms: List of related search terms
        
    Returns:
        dict: Result info with coordinates, address, map image path
    """
    folder_name = os.path.basename(os.path.dirname(image_path))
    results_dir = os.path.join(OUTPUT_BASE, folder_name)
    os.makedirs(results_dir, exist_ok=True)
    
    result_info = {
        "location": location,
        "coordinates": None,
        "formatted_address": None,
        "map_image": None,
        "success": False
    }
    
    if not location or location.lower().startswith("failed") or location.lower() == "unknown location":
        return result_info
    
    try:
        lat, lng, address = None, None, None
        
        # Try related terms first
        if related_terms:
            for term in related_terms:
                try:
                    lat, lng, address = get_coordinates_googlemaps(term, verbose=False)
                    if lat and lng:
                        result_info["coordinates"] = (lat, lng)
                        result_info["formatted_address"] = address
                        result_info["location_source"] = f"related_term:{term}"
                        break
                except:
                    continue
        
        # Try original location
        if not lat or not lng:
            lat, lng, address = get_coordinates_with_retry(location, try_variants=True)
            if lat and lng:
                result_info["coordinates"] = (lat, lng)
                result_info["formatted_address"] = address
                result_info["location_source"] = "original_location"
        
        # Generate map image
        if lat and lng:
            map_path = save_map_for_location(
                location_name=location,
                lat=lat,
                lng=lng,
                folder_path=results_dir,
                filename=MAP_FILENAME,
                street_image_path=None if is_workshop else image_path
            )
            if map_path:
                result_info["map_image"] = map_path
                result_info["success"] = True
        
    except Exception as e:
        pass
    
    return result_info

