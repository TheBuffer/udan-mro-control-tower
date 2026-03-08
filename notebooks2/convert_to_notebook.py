"""Convert Python script with cell markers to Jupyter notebook"""
import json

def convert_py_to_ipynb(py_file, ipynb_file):
    with open(py_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    cells = []
    current_cell = {'type': 'code', 'content': []}
    
    for line in content.split('\n'):
        if line.startswith('# %% [markdown]'):
            if current_cell['content']:
                cells.append(current_cell)
            current_cell = {'type': 'markdown', 'content': []}
        elif line.startswith('# %%'):
            if current_cell['content']:
                cells.append(current_cell)
            current_cell = {'type': 'code', 'content': []}
        else:
            if current_cell['type'] == 'markdown' and line.startswith('# '):
                current_cell['content'].append(line[2:])
            else:
                current_cell['content'].append(line)
    
    if current_cell['content']:
        cells.append(current_cell)
    
    notebook = {
        "cells": [],
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3"
            },
            "language_info": {
                "name": "python",
                "version": "3.12.0"
            }
        },
        "nbformat": 4,
        "nbformat_minor": 4
    }
    
    for cell in cells:
        if cell['type'] == 'markdown':
            notebook['cells'].append({
                "cell_type": "markdown",
                "metadata": {},
                "source": [line + '\n' for line in cell['content'] if line.strip()]
            })
        else:
            notebook['cells'].append({
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [line + '\n' for line in cell['content']]
            })
    
    with open(ipynb_file, 'w', encoding='utf-8') as f:
        json.dump(notebook, f, indent=1)
    
    print(f"Converted {py_file} to {ipynb_file}")

if __name__ == '__main__':
    convert_py_to_ipynb('component_diagnosis.py', '04_component_level_diagnosis.ipynb')
