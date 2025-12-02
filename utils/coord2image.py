"""
Module to convert coordinates to map images
"""

import os
import sys
import json
# Set matplotlib backend to Agg (no GUI required)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import requests
from urllib.parse import urlencode
import io

# Add parent directory to path for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.config import GOOGLE_MAPS_API_KEY

def get_google_maps_api_key():
    """
    Get Google Maps API key from config.
    
    Returns:
        str: Google Maps API key
    """
    return GOOGLE_MAPS_API_KEY

def get_map_image(latitude, longitude, zoom=15, size=(800, 600), scale=2, map_type="satellite", filename=None):
    """
    Generate map image using Google Static Maps API with given latitude and longitude.
    
    Args:
        latitude (float): Latitude
        longitude (float): Longitude
        zoom (int, optional): Zoom level (1-20, default: 15)
        size (tuple, optional): Image size (width, height) (default: (800, 600))
        scale (int, optional): Resolution scale (1 or 2, default: 2)
        map_type (str, optional): Map type (satellite, roadmap, hybrid, terrain)
        filename (str, optional): File name to save. If None, returns image object without saving
        
    Returns:
        str or Image: Image file path or image object
    """
    # Get API key
    api_key = get_google_maps_api_key()
    if not api_key:
        print("Error: Google Maps API key is not set.")
        return None
    
    # Adjust image size (Google Static Maps API limit)
    width, height = size
    # Google Static Maps API has max 640x640 limit (1280x1280 when scale=2)
    if width > 640 or height > 640:
        # Maintain aspect ratio and scale down
        ratio = min(640 / width, 640 / height)
        width = int(width * ratio)
        height = int(height * ratio)
        print(f"Warning: Image size adjusted to {width}x{height} (Google Static Maps API limit)")
    
    # Set API request parameters
    params = {
        "center": f"{latitude},{longitude}",
        "zoom": zoom,
        "size": f"{width}x{height}",
        "scale": scale,
        "maptype": map_type,
        "key": api_key
    }
    
    # Generate URL
    url = "https://maps.googleapis.com/maps/api/staticmap?" + urlencode(params)
    
    print(f"Downloading image from Google Static Maps API...")
    
    try:
        # Send request
        response = requests.get(url)
        
        # Check response
        if response.status_code == 200:
            # Check if response is actually an image (not error message)
            content_type = response.headers.get('Content-Type', '')
            if 'image' not in content_type:
                print(f"Error: API response is not an image. Content-Type: {content_type}")
                print(f"Response content: {response.text[:500]}")
                return None
            
            # Convert to image object
            image = Image.open(io.BytesIO(response.content))
            
            # Save image if filename is provided
            if filename:
                # Convert to absolute path
                abs_filename = os.path.abspath(filename)
                dir_path = os.path.dirname(abs_filename)
                
                # Create directory
                os.makedirs(dir_path, exist_ok=True)
                
                try:
                    # Convert P mode image to RGB (for JPEG saving)
                    if image.mode == 'P' and (abs_filename.lower().endswith('.jpg') or abs_filename.lower().endswith('.jpeg')):
                        image = image.convert('RGB')
                    
                    # Set format based on file extension
                    if abs_filename.lower().endswith('.jpg') or abs_filename.lower().endswith('.jpeg'):
                        image.save(abs_filename, format='JPEG')
                    else:
                        image.save(abs_filename, format='PNG')
                    
                    print(f"Map image saved: {abs_filename}")
                    return abs_filename
                except Exception as save_error:
                    print(f"Error saving image to {abs_filename}: {save_error}")
                    import traceback
                    traceback.print_exc()
                    return None
            
            # Return image object if filename not provided
            return image
        else:
            print(f"Error: Map download failed. HTTP {response.status_code}")
            print(f"Response content: {response.text[:500]}")
            
            # Try to parse API error message
            try:
                error_data = response.json()
                if 'error_message' in error_data:
                    print(f"API error message: {error_data['error_message']}")
                if 'error' in error_data:
                    print(f"API error: {error_data['error']}")
            except:
                pass
            
            return None
            
    except Exception as e:
        print(f"Error occurred during map download: {str(e)}")
        return None

def save_map_for_location(location_name, lat, lng, folder_path, filename="map.png", zoom=18, street_image_path=None):
    """
    Save Google Maps static image for given coordinates.
    
    Args:
        location_name (str): Location name
        lat (float): Latitude
        lng (float): Longitude
        folder_path (str): Folder path to save
        filename (str): File name to save (default: "map.png")
        zoom (int): Zoom level (default: 18)
        street_image_path (str, optional): Street image path (for comparison image generation)
        
    Returns:
        str: Saved image path or None on error
    """
    print(f"Creating map for '{location_name}' at coordinates ({lat}, {lng})")
    print(f"Using zoom level: {zoom}")
    
    # Set image save path
    map_image_path = os.path.join(folder_path, filename)
    
    try:
        # Create folder
        os.makedirs(folder_path, exist_ok=True)
        
        # Generate and save image using Google Maps API
        result = get_map_image(lat, lng, zoom=zoom, size=(800, 800), 
                     map_type="satellite", filename=map_image_path)
        
        # Check result
        if result:
            print(f"Map image successfully saved to: {result}")
            # Verify file exists
            if os.path.exists(result):
                file_size = os.path.getsize(result)
                print(f"Saved file size: {file_size} bytes")
            else:
                print(f"Warning: File was reported as saved but does not exist at: {result}")
                return None
        else:
            print(f"Error: get_map_image returned None - map generation failed")
            return None
        
        # Generate comparison image with street and satellite images (optional)
        if street_image_path and os.path.exists(street_image_path):
            # Original satellite image path
            original_satellite_path = None
            
            # Extract folder name
            folder_name = os.path.basename(folder_path)
            satellite_dir = '/home/mjh/selenium/satellite'
            
            # Check original satellite image path
            original_satellite_path = os.path.join(satellite_dir, folder_name, f"{folder_name}.jpg")
            
            if os.path.exists(original_satellite_path):
                print(f"Found original satellite image: {original_satellite_path}")
                # Create comparison image
                comparison_path = os.path.join(folder_path, "comparison.png")
                create_comparison_image(street_image_path, original_satellite_path, 
                                       map_image_path, comparison_path)
                print(f"Three-way comparison visualization saved to: {comparison_path}")
            else:
                print(f"Warning: Original satellite image not found at: {original_satellite_path}")
        
        return result if result else map_image_path
    except Exception as e:
        print(f"Error creating map image: {e}")
        import traceback
        traceback.print_exc()
        return None

def compare_and_visualize(original_image_path, map_image_path, output_folder, location_name):
    """
    Compare and visualize the original satellite image with the generated map image.
    
    Args:
        original_image_path (str): Original satellite image path
        map_image_path (str): Generated map image path
        output_folder (str): Output folder path to save result image
        location_name (str): Location name (for title display)
    """
    try:
        # Load images
        original_img = Image.open(original_image_path)
        map_img = Image.open(map_image_path)
        
        # Output file path
        output_file = os.path.join(output_folder, "comparison.png")
        
        # Matplotlib visualization
        plt.figure(figsize=(12, 6))
        
        # Original image
        plt.subplot(1, 2, 1)
        plt.imshow(np.array(original_img))
        plt.title("Original Satellite Image")
        plt.axis('off')
        
        # Generated map image
        plt.subplot(1, 2, 2)
        plt.imshow(np.array(map_img))
        plt.title(f"Generated Map: {location_name}")
        plt.axis('off')
        
        # Overall title
        plt.suptitle(f"Location Comparison: {location_name}", fontsize=16)
        plt.tight_layout()
        
        # Save
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Comparison visualization saved to: {output_file}")
        
        # Clean up memory
        plt.close()
        
    except Exception as e:
        print(f"Error creating comparison visualization: {e}")
        import traceback
        traceback.print_exc()

def compare_three_images(street_image_path, satellite_image_path, map_image_path, output_folder, location_name):
    """
    Compare and visualize the street image, satellite image, and generated map image.
    
    Args:
        street_image_path (str): Street image path
        satellite_image_path (str): Satellite image path
        map_image_path (str): Generated map image path
        output_folder (str): Output folder path to save result image
        location_name (str): Location name (for title display)
    """
    try:
      
        street_img = Image.open(street_image_path)
        satellite_img = Image.open(satellite_image_path)
        map_img = Image.open(map_image_path)
        
     
        output_file = os.path.join(output_folder, "comparison.png")
        
       
        plt.figure(figsize=(15, 5))
        
     
        plt.subplot(1, 3, 1)
        plt.imshow(np.array(street_img))
        plt.title("Input Street Image")
        plt.axis('off')
        
        
        plt.subplot(1, 3, 2)
        plt.imshow(np.array(satellite_img))
        plt.title("Original Satellite Image")
        plt.axis('off')
        
        # Generated map image
        plt.subplot(1, 3, 3)
        plt.imshow(np.array(map_img))
        plt.title(f"Generated Map")
        plt.axis('off')
        
        # Overall title
        plt.suptitle(f"Location Comparison: {location_name}", fontsize=16)
        plt.tight_layout()
        
        # Save
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Three-way comparison visualization saved to: {output_file}")
        
        # Clean up memory
        plt.close()
        
    except Exception as e:
        print(f"Error creating three-way comparison visualization: {e}")
        import traceback
        traceback.print_exc()

def create_comparison_image(street_image_path, satellite_image_path, map_image_path, output_path, width=800):
    """
    Create a visualization image comparing three images (street view, original satellite, map) side by side.
    
    Args:
        street_image_path (str): Street view image path
        satellite_image_path (str): Original satellite image path
        map_image_path (str): Map image path
        output_path (str): Output image path to save
        width (int): Width of each image (default: 800px)
        
    Returns:
        str: Saved image path or None on error
    """
    try:
        # Load three images
        images = []
        titles = ["Street View", "Original Satellite", "Generated Map"]
        paths = [street_image_path, satellite_image_path, map_image_path]
        
        for path in paths:
            if not os.path.exists(path):
                print(f"Warning: Image file does not exist: {path}")
                return None
        
        print("Creating image comparison visualization...")
        
        for i, path in enumerate(paths):
            img = Image.open(path)
            # Maintain aspect ratio while matching width
            aspect_ratio = img.width / img.height
            new_height = int(width / aspect_ratio)
            img = img.resize((width, new_height), Image.LANCZOS)
            images.append((img, titles[i], new_height))
        
        # Calculate maximum height
        max_height = max(img[2] for img in images)
        
        # Set title area height and padding
        title_height = 40
        padding = 10
        
        # Calculate final image size (3 images + padding)
        total_width = width * 3 + padding * 4
        total_height = max_height + title_height + padding * 2
        
        # Create empty image
        comparison = Image.new('RGB', (total_width, total_height), (255, 255, 255))
        draw = ImageDraw.Draw(comparison)
        
        # Set font (adjust according to system)
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except:
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
            except:
                # Use default font if not found
                font = ImageFont.load_default()
        
        # Paste each image
        for i, (img, title, height) in enumerate(images):
            x_offset = padding + i * (width + padding)
            y_offset = padding + title_height
            
            # Center align image (vertically)
            if height < max_height:
                y_offset += (max_height - height) // 2
                
            # Paste image
            comparison.paste(img, (x_offset, y_offset))
            
            # Add title
            title_x = x_offset + (width - draw.textlength(title, font=font)) // 2
            draw.text((title_x, padding), title, fill=(0, 0, 0), font=font)
        
        # Save
        comparison.save(output_path)
        print(f"Comparison image saved: {output_path}")
        return output_path
    
    except Exception as e:
        print(f"Error occurred during comparison image creation: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

# Test code
if __name__ == "__main__":
    # Test with University of Michigan coordinates (folder 1553)
    location_name = "University of Michigan"
    lat, lng = 42.2942142, -83.7100389
    folder_name = "1553"
    
    # Create output folder
    output_folder = f"/home/mjh/selenium/results/{folder_name}"
    os.makedirs(output_folder, exist_ok=True)
    
    # Street image path
    street_image_path = f"/home/mjh/selenium/street/{folder_name}/1.jpg"
    
    # Generate test image and comparison
    result = save_map_for_location(
        location_name=location_name, 
        lat=lat, 
        lng=lng, 
        folder_path=output_folder, 
        filename="map.png",
        street_image_path=street_image_path
    )
    
    if result:
        print(f"Test successful: {result}")
    else:
        print("Test failed")