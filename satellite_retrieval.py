import os
import sys
import glob
import torch
import numpy as np
import pandas as pd
from PIL import Image
from tqdm import tqdm
from transformers import AutoImageProcessor, AutoModel
import torch.nn.functional as F
import torchvision.transforms as T
import argparse
from sklearn.decomposition import PCA

# Add parent directory to path for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.config import STREET_DIR, SATELLITE_DIR, RESULTS_DIR

# Load DINOv2 model and processor
processor = AutoImageProcessor.from_pretrained("facebook/dinov2-base")
model = AutoModel.from_pretrained("facebook/dinov2-base")

# Image transformation
transform = T.Compose([
    T.Resize((224, 224)),
    T.ToTensor(),
])

def extract_dinov2_feat(img_path):
    """Extract image features using DINOv2"""
    try:
        image = Image.open(img_path).convert("RGB")
        inputs = processor(images=image, return_tensors="pt")
        
        with torch.no_grad():
            outputs = model(**inputs)
            # Use CLS token embedding
            feat = outputs.last_hidden_state[:, 0, :]
            feat = F.normalize(feat, dim=1)
        
        return feat.squeeze().numpy()
    except Exception as e:
        print(f"Error processing {img_path}: {e}")
        return None

def compute_similarity(query_feat, gallery_feats):
    """Compute cosine similarity between query and gallery images"""
    similarities = np.dot(gallery_feats, query_feat)
    return similarities

def retrieval_evaluation(use_pca=False, pca_dim=None):
    """Evaluate satellite image retrieval performance"""
    print("Starting satellite image retrieval evaluation...")
    
    # 1. Find generated map images from results folder
    query_images = []
    for folder in os.listdir(RESULTS_DIR):
        map_path = os.path.join(RESULTS_DIR, folder, "map.png")
        if os.path.exists(map_path):
            query_images.append((folder, map_path))
    
    print(f"Found {len(query_images)} query images from results")
    
    # 2. Collect all satellite images (gallery)
    gallery_images = []
    gallery_folders = []
    
    for folder in os.listdir(SATELLITE_DIR):
        if os.path.isdir(os.path.join(SATELLITE_DIR, folder)):
            sat_img_path = os.path.join(SATELLITE_DIR, folder, f"{folder}.jpg")
            if os.path.exists(sat_img_path):
                gallery_images.append(sat_img_path)
                gallery_folders.append(folder)
    
    print(f"Found {len(gallery_images)} gallery images from satellite folders")
    
    # 3. Extract features from gallery images
    print("Extracting features from gallery images...")
    gallery_feats = []
    valid_gallery_folders = []
    
    for img_path, folder in tqdm(zip(gallery_images, gallery_folders), total=len(gallery_images)):
        feat = extract_dinov2_feat(img_path)
        if feat is not None:
            gallery_feats.append(feat)
            valid_gallery_folders.append(folder)
    
    gallery_feats = np.array(gallery_feats)
    print(f"Extracted features from {len(gallery_feats)} valid gallery images")
    
    # Apply PCA whitening (optional)
    if use_pca:
        if pca_dim is not None:
            n_components = min(pca_dim, gallery_feats.shape[0], gallery_feats.shape[1])
        else:
            n_components = min(128, gallery_feats.shape[0], gallery_feats.shape[1])
        pca = PCA(n_components=n_components, whiten=True)
        pca.fit(gallery_feats)
        print(f"Applied PCA whitening: {len(gallery_feats)} gallery images (PCA {n_components}D)")
        gallery_proj = pca.transform(gallery_feats)
    else:
        gallery_proj = gallery_feats
        pca = None
    
    # 4. Perform retrieval and evaluation for each query image
    correct_top1 = 0
    correct_top5 = 0
    correct_top10 = 0
    total_queries = 0
    
    print("Performing retrieval evaluation...")
    results = []
    
    for folder, query_path in tqdm(query_images):
        # Extract query features
        query_feat = extract_dinov2_feat(query_path)
        if query_feat is None:
            continue
        
        # Apply PCA (optional)
        if use_pca and pca is not None:
            query_feat = pca.transform(query_feat.reshape(1, -1)).squeeze()
        
        # Compute similarity
        similarities = compute_similarity(query_feat, gallery_proj)
        
        # Get top K results
        top_indices = np.argsort(similarities)[::-1]
        top_folders = [valid_gallery_folders[i] for i in top_indices]
        
        # Check if matches GT
        is_correct_top1 = folder in top_folders[:1]
        is_correct_top5 = folder in top_folders[:5]
        is_correct_top10 = folder in top_folders[:10]
        
        # Accumulate results
        correct_top1 += int(is_correct_top1)
        correct_top5 += int(is_correct_top5)
        correct_top10 += int(is_correct_top10)
        total_queries += 1
        
        # Save results
        results.append({
            'query_folder': folder,
            'top1_match': top_folders[0] if len(top_folders) > 0 else None,
            'is_correct_top1': is_correct_top1,
            'is_correct_top5': is_correct_top5,
            'is_correct_top10': is_correct_top10,
            'top10_matches': top_folders[:10] if len(top_folders) >= 10 else top_folders
        })
    
    # 5. Calculate and print final accuracy
    if total_queries > 0:
        top1_acc = correct_top1 / total_queries * 100
        top5_acc = correct_top5 / total_queries * 100
        top10_acc = correct_top10 / total_queries * 100
        
        print(f"\nRetrieval Evaluation Results:")
        print(f"Total queries: {total_queries}")
        print(f"Top-1 Accuracy: {top1_acc:.2f}%")
        print(f"Top-5 Accuracy: {top5_acc:.2f}%")
        print(f"Top-10 Accuracy: {top10_acc:.2f}%")
        
        # Save results to CSV file
        df = pd.DataFrame(results)
        df.to_csv(os.path.join(RESULTS_DIR, "retrieval_results.csv"), index=False)
        print(f"Detailed results saved to {os.path.join(RESULTS_DIR, 'retrieval_results.csv')}")
        
        return top1_acc, top5_acc, top10_acc, df
    else:
        print("No valid queries found for evaluation.")
        return 0, 0, 0, None

def visualize_results(df, num_examples=5):
    """Visualize results (success and failure cases)"""
    import matplotlib.pyplot as plt
    from matplotlib.gridspec import GridSpec
    
    # Select success and failure cases
    success_cases = df[df['is_correct_top1']].head(num_examples)
    failure_cases = df[~df['is_correct_top1']].head(num_examples)
    
    for case_type, cases in [("Success", success_cases), ("Failure", failure_cases)]:
        if len(cases) == 0:
            continue
            
        for _, row in cases.iterrows():
            query_folder = row['query_folder']
            top_match = row['top1_match']
            
            # Image paths
            query_map = os.path.join(RESULTS_DIR, query_folder, "map.png")
            query_street = glob.glob(os.path.join(STREET_DIR, query_folder, "*.jpg"))[0]
            gallery_match = os.path.join(SATELLITE_DIR, top_match, f"{top_match}.jpg")
            ground_truth = os.path.join(SATELLITE_DIR, query_folder, f"{query_folder}.jpg")
            
            # Visualization
            fig = plt.figure(figsize=(12, 8))
            gs = GridSpec(2, 2, figure=fig)
            
            ax1 = fig.add_subplot(gs[0, 0])
            ax1.imshow(Image.open(query_street))
            ax1.set_title(f"Query Street Image\n(Folder: {query_folder})")
            ax1.axis('off')
            
            ax2 = fig.add_subplot(gs[0, 1])
            ax2.imshow(Image.open(query_map))
            ax2.set_title("Generated Map")
            ax2.axis('off')
            
            ax3 = fig.add_subplot(gs[1, 0])
            ax3.imshow(Image.open(ground_truth))
            ax3.set_title(f"Ground Truth Satellite\n(Folder: {query_folder})")
            ax3.axis('off')
            
            ax4 = fig.add_subplot(gs[1, 1])
            ax4.imshow(Image.open(gallery_match))
            ax4.set_title(f"Top-1 Match\n(Folder: {top_match})")
            ax4.axis('off')
            
            plt.suptitle(f"{case_type} Case: {query_folder}", fontsize=16)
            plt.tight_layout()
            plt.savefig(os.path.join(RESULTS_DIR, f"{case_type.lower()}_case_{query_folder}.png"))
            plt.close()
            
        print(f"Visualized {len(cases)} {case_type.lower()} cases")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--pca', action='store_true', help='Apply PCA whitening')
    parser.add_argument('--pca_dim', type=int, choices=[512, 256, 128], default=None, help='PCA dimension (128, 256, 512)')
    args = parser.parse_args()
    
    # Run evaluation
    top1_acc, top5_acc, top10_acc, results_df = retrieval_evaluation(use_pca=args.pca, pca_dim=args.pca_dim)
    
    # Visualize results (optional)
    if results_df is not None and len(results_df) > 0:
        try:
            visualize_results(results_df)
        except Exception as e:
            print(f"Error during visualization: {e}")