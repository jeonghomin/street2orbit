import subprocess
import os
import time
import signal
import tempfile
import re
from contextlib import contextmanager

# Context manager for time limit
@contextmanager
def time_limit(seconds):
    """
    A context manager for setting a time limit on a block of code
    """
    def signal_handler(signum, frame):
        raise TimeoutError(f"Operation timed out after {seconds} seconds")
    
    signal.signal(signal.SIGALRM, signal_handler)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)  # Clear timer

def is_ollama_installed():
    """
    Check if Ollama is installed
    """
    try:
        result = subprocess.run(
            ["which", "ollama"], 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE,
            timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False

def is_model_available(model_name):
    """
    Check if the specified Ollama model is available
    """
    try:
        result = subprocess.run(
            ["ollama", "list"], 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE,
            timeout=5
        )
        
        if result.returncode != 0:
            return False
            
        output = result.stdout.decode("utf-8")
        return model_name in output
    except Exception:
        return False

def query_ollama(prompt, model="mistral", timeout=60):
    """
    Send a prompt to the Ollama model and return the response.
    
    Args:
        prompt (str): The prompt to send to the model
        model (str): The Ollama model to use (default: "mistral")
        timeout (int): Time limit in seconds (default: 60)
        
    Returns:
        str: The model's response
    """
    start_time = time.time()
    
    # Save prompt (for debugging)
    temp_prompt_file = os.path.join(tempfile.gettempdir(), "ollama_prompt.txt")
    with open(temp_prompt_file, "w", encoding="utf-8") as f:
        f.write(prompt)
    
    # Check Ollama installation
    if not is_ollama_installed():
        print("Ollama is not installed or not in PATH")
        return "ERROR: Ollama is not installed or not in PATH"
    
    # Check model availability
    if not is_model_available(model):
        print(f"Warning: Model '{model}' may not be available. Attempting anyway...")
    
    try:
        # Set time limit
        with time_limit(timeout):
            # Modify prompt to respond in English
            enhanced_prompt = f"Please respond in English only. {prompt}"
            
            # Send prompt to Ollama model
            process = subprocess.Popen(
                ["ollama", "run", model],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = process.communicate(input=enhanced_prompt)
            
            if stderr:
                print(f"⚠️ Stderr output: {stderr}")
            
            if process.returncode != 0:
                error_msg = f"Ollama process exited with code {process.returncode}"
                print(f"❌ {error_msg}")
                return f"ERROR: {error_msg}"
            
           
            if re.search(r'[가-힣]', stdout):
                print("⚠️ Response contains Korean characters despite English instruction")
            
            
            temp_response_file = os.path.join(tempfile.gettempdir(), "ollama_response.txt")
            with open(temp_response_file, "w", encoding="utf-8") as f:
                f.write(stdout)
            print(f"💾 Response saved to: {temp_response_file}")
            
            elapsed_time = time.time() - start_time
            print(f"⏱️ Ollama query completed in {elapsed_time:.2f} seconds")
            
            return stdout.strip()
            
    except TimeoutError as e:
        print(f"⏱️ {str(e)}")
        return f"ERROR: {str(e)}"
    except subprocess.TimeoutExpired:
        print(f"⏱️ Subprocess timed out after {timeout} seconds")
        return f"ERROR: Subprocess timed out after {timeout} seconds"
    except Exception as e:
        print(f"❌ Error querying Ollama: {str(e)}")
        return f"ERROR: {str(e)}"


if __name__ == "__main__":
    test_prompt = "What is the capital of France?"
    print(f"Testing Ollama with prompt: '{test_prompt}'")
    response = query_ollama(test_prompt)
    print(f"\nResponse preview: {response[:100]}..." if len(response) > 100 else f"\nResponse: {response}")

