# From Street to Orbit: Training-Free Cross-View Retrieval via Location Semantics and LLM Guidance

[![arXiv](https://img.shields.io/badge/arXiv-2511.09820-b31b1b.svg)](https://arxiv.org/abs/2511.09820)

[![Paper](https://img.shields.io/badge/Paper-WACV%202026-blue)](https://jeonghomin.github.io/street2orbit.github.io/)

Official implementation of **"From Street to Orbit: Training-Free Cross-View Retrieval via Location Semantics and LLM Guidance"** (WACV 2026).

## 📋 Overview

This system extracts location information from street view images using:
- **Image Search**: Google Image Search and Google Lens for finding related information
- **Text Extraction**: Web scraping to extract location-related text from search results
- **LLM Inference**: Large language models (Ollama/Mistral) to infer location from extracted text
- **Geocoding**: Google Maps API to convert location names to coordinates
- **Map Generation**: Google Static Maps API to generate satellite map images
- **Retrieval Evaluation**: DINOv2-based image retrieval with optional PCA whitening


## Project Structure

```
.
├── main.py                      # Main execution script
├── satellite_retrieval.py        # Retrieval evaluation script
├── config/
│   └── config.py                # Configuration settings
├── utils/                       # Utility modules
│   ├── llama.py                 # LLM interface (Ollama)
│   ├── text_extractor.py        # Web text extraction
│   ├── location2coord.py       # Geocoding (Google Maps API)
│   ├── coord2image.py          # Map image generation
│   ├── location_inference.py   # Location inference logic
│   ├── selenium_utils.py       # Browser automation
│   └── file_utils.py           # File operations
├── results/                     # Output directory
└── assets/                     # Additional resources
```

## Requirements

- Python 3.8+
- Chrome browser
- ChromeDriver (automatically managed by webdriver-manager)
- Ollama with Mistral model
- Google Maps API key

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd selenium
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Install and setup Ollama:
```bash
# Install Ollama (see https://ollama.ai)
ollama pull mistral
```

4. Configure the system:
Edit `config/config.py` to set:
- Input/output directories
- Google Maps API key
- LLM model settings

## Usage

### Location Inference

Process street view images to infer locations and generate map images:

```bash
# Process all folders
python main.py

# Reprocess only folders without map files
python main.py --reprocess-missing
```

### Retrieval Evaluation

Evaluate cross-view retrieval performance:

```bash
# Standard evaluation
python satellite_retrieval.py

# With PCA whitening (128D)
python satellite_retrieval.py --pca

# With PCA whitening (256D)
python satellite_retrieval.py --pca --pca_dim 256
```

## Output

For each processed folder:
- `location_results.json`: Location inference results with coordinates
- `map.png`: Generated satellite map image
- `descriptions/`: Extracted text from web pages
- `related_searches.txt`: Related search terms

Retrieval evaluation outputs:
- `retrieval_results.csv`: Detailed retrieval results
- Visualization images for success/failure cases

## Configuration

Key settings in `config/config.py`:

- `INPUT_FOLDER`: Directory containing street view images
- `OUTPUT_BASE`: Output directory for results
- `GOOGLE_MAPS_API_KEY`: Your Google Maps API key
- `LLM_MODEL`: LLM model name (default: "mistral")
- `TARGET_IMAGE`: Image to process per folder (default: "1.jpg")

## Citation

If you use this code in your research, please cite:

```bibtex
@misc{street2orbit2025,
  title={From Street to Orbit: Training-Free Cross-View Retrieval via Location Semantics and LLM Guidance},
  author={Min, Jeongho and Kim, Dongyoung and Lee, Jaehyup},
  year={2025},
  howpublished={\url{https://github.com/yourusername/selenium}}
}
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- DINOv2 model: [facebookresearch/dinov2](https://github.com/facebookresearch/dinov2)
- Ollama: [ollama/ollama](https://github.com/ollama/ollama)

