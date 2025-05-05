#!/bin/bash

# --- Couleurs ---
RED='\033[0;31m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # Reset

# Fonction pour les titres visibles
function print_title() {
  local msg=">>> $1 <<<"
  local len=${#msg}
  local border=$(printf '#%.0s' $(seq 1 $len))
  echo -e "\n${BOLD}${CYAN}${border}\n${msg}\n${border}${NC}"
}

# --- Définir des valeurs par défaut ---
DEFAULT_INPUT_GRAPH="/usr/local/gratools/data-gratools/Rice/Og_cactus.gfa.gz"
DEFAULT_SCRIPT_DIR="$(dirname "$0")/"
DEFAULT_MD5_DIR="$(dirname "$0")/md5sum_tests"

INPUT_GRAPH=${INPUT_GRAPH:-$DEFAULT_INPUT_GRAPH}
SCRIPT_DIR=${SCRIPT_DIR:-$DEFAULT_SCRIPT_DIR}
MD5_DIR=${MD5_DIR:-$DEFAULT_MD5_DIR}

# --- Vérification ---
if [ -z "$INPUT_GRAPH" ] || [ -z "$MD5_DIR" ] || [ -z "$SCRIPT_DIR" ]; then
  echo -e "${RED}Erreur : Variables non définies.${NC}"
  exit 1
else
  echo -e "${GREEN}Utilisation des chemins suivants :${NC}"
  echo "INPUT_GRAPH: $INPUT_GRAPH"
  echo "SCRIPT_DIR: $SCRIPT_DIR"
  echo "MD5_DIR: $MD5_DIR"
fi

# --- Lancement des tests ---
print_title "Exécution des tests avec pytest"

# Test 'index'
print_title "Test : index"
rm -rf "$INPUT_GRAPH/Og_cactus_GraTools_INDEX"
pytest --noconftest "$SCRIPT_DIR/test_cmd.py" --gfa="$INPUT_GRAPH" --command_base="index -t 6" --reference_md5_file="$MD5_DIR/md5sum_index.txt"

# Test 'list_samples'
print_title "Test : list_samples"
pytest "$SCRIPT_DIR/test_cmd.py" --gfa="$INPUT_GRAPH" --command_base="list_samples --save -t 6" --reference_md5_file="$MD5_DIR/md5sum_list_samples.txt"

# Test 'list_chr'
print_title "Test : list_chr"
pytest "$SCRIPT_DIR/test_cmd.py" --gfa="$INPUT_GRAPH" --command_base="list_chr --save -t 6" --reference_md5_file="$MD5_DIR/md5sum_list_chr.txt"

# Test 'list_chr_full'
print_title "Test : list_chr_full"
pytest "$SCRIPT_DIR/test_cmd.py" --gfa="$INPUT_GRAPH" --command_base="list_chr --save -t 6 --full" --reference_md5_file="$MD5_DIR/md5sum_list_chr_full.txt"

# Test 'extract_sub_graph'
print_title "Test : extract_sub_graph"
pytest "$SCRIPT_DIR/test_cmd.py" --gfa="$INPUT_GRAPH" --command_base="extract_sub_graph -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t 6" --reference_md5_file="$MD5_DIR/md5sum_extract.txt"

# Test 'get_fasta'
print_title "Test : get_fasta"
pytest "$SCRIPT_DIR/test_cmd.py" --gfa="$INPUT_GRAPH" --command_base="get_fasta -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t 6" --reference_md5_file="$MD5_DIR/md5sum_get_fasta.txt"

print_title "✅ Tous les tests ont été exécutés."
