import json
import os

def process_orbit_file(file_path):
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)

        # Safely get merkle root, default to empty string
        root = data.get('merkle_root', '')

        # Ensure build directory exists
        os.makedirs('build', exist_ok=True)

        # Append to merkle chain file
        with open('build/merkle_chain.txt', 'a') as fp:
            fp.write(f'{file_path}:{root}\n')

        print(f'Merkle {root} for {file_path}')
        return root

    except Exception as e:
        print(f'Error processing {file_path}: {e}')
        return ''

# Global tracking of previous root
prev_root = ''

# Find and process all orbit JSON files
orbit_files = [f for f in os.listdir('src') if f.endswith('.cpp2.orbits.json')]
for orbit_file in sorted(orbit_files):
    full_path = os.path.join('src', orbit_file)
    current_root = process_orbit_file(full_path)
    prev_root = current_root