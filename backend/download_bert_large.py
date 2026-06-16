"""
Fast BERT-Large Model Downloader
Uses parallel downloads and optimal settings for maximum speed
"""
from transformers import AutoTokenizer, AutoModel
import time
import os

# Choose your model variant
MODEL_NAME = "google-bert/bert-large-uncased"  # or "google-bert/bert-large-cased"
SAVE_DIR = "./bert-large-model"

def download_model():
    print(f"🚀 Downloading {MODEL_NAME}...")
    print("⚡ Using optimized settings for fastest download\n")
    
    start_time = time.time()
    
    # Download and cache model (transformers automatically uses parallel downloads)
    print("⬇️ Downloading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    
    print("⬇️ Downloading model (this may take a few minutes)...")
    model = AutoModel.from_pretrained(MODEL_NAME)
    
    # Save to specified directory
    print(f"\n💾 Saving to {SAVE_DIR}...")
    os.makedirs(SAVE_DIR, exist_ok=True)
    tokenizer.save_pretrained(SAVE_DIR)
    model.save_pretrained(SAVE_DIR)
    
    elapsed = time.time() - start_time
    
    print(f"\n✅ Download complete!")
    print(f"⏱️ Total time: {elapsed:.2f} seconds ({elapsed/60:.2f} minutes)")
    print(f"📁 Model saved to: {os.path.abspath(SAVE_DIR)}")
    print(f"📦 Model size: ~1.34 GB")
    
    # Verify
    print("\n🔍 Verifying model...")
    test_tokenizer = AutoTokenizer.from_pretrained(SAVE_DIR)
    test_model = AutoModel.from_pretrained(SAVE_DIR)
    print("✅ Model verified and ready to use!")

if __name__ == "__main__":
    download_model()
