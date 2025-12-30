import json
import os

def convert(input_path, output_path):
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            count = 0
            for item in data:
                src = item.get('original_text', '').replace('\t', ' ').replace('\n', '')
                trg = item.get('correct_text', '').replace('\t', ' ').replace('\n', '')
                if src and trg:
                    f.write(f"{src}\t{trg}\n")
                    count += 1
        print(f"Converted {count} items from {input_path} to {output_path}")
    except Exception as e:
        print(f"Failed to convert {input_path}: {e}")

if __name__ == '__main__':
    base_dir = 'csc_sample'
    if os.path.exists(base_dir):
        for file in os.listdir(base_dir):
            if file.endswith('.json'):
                in_path = os.path.join(base_dir, file)
                out_path = os.path.join(base_dir, file.replace('.json', '.tsv'))
                convert(in_path, out_path)
    else:
        print(f"Directory {base_dir} not found. Please place your JSON files there.")
