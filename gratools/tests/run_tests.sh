#!/bin/bash

# Définir des valeurs par défaut pour les variables
DEFAULT_INPUT_GRAPH="/usr/local/gratools/data-gratools/Rice/Og_cactus.gfa.gz"
DEFAULT_MD5_DIR="$(dirname "$0")/md5_files"  # Utiliser le chemin relatif du script

# Utiliser les variables d'environnement si elles sont définies, sinon utiliser les valeurs par défaut
INPUT_GRAPH=${INPUT_GRAPH:-$DEFAULT_INPUT_GRAPH}
MD5_DIR=${MD5_DIR:-$DEFAULT_MD5_DIR}

# Vérifier que les variables nécessaires sont définies
if [ -z "$INPUT_GRAPH" ] || [ -z "$MD5_DIR" ]; then
  echo "Les variables INPUT_GRAPH ou MD5_DIR ne sont pas définies."
  exit 1
else
  echo "Utilisation des chemins suivants :"
  echo "INPUT_GRAPH: $INPUT_GRAPH"
  echo "MD5_DIR: $MD5_DIR"
fi

# Exécuter tous les tests avec pytest
echo "Exécution des tests avec pytest..."

# Test pour la commande 'index'
echo "Test pour la commande 'index'..."
pytest $MD5_DIR/test_cmd.py --gfa=\"$INPUT_GRAPH\" --command_base="index -t 6" --reference_md5_file=\"$MD5_DIR'/md5sum_index.txt'\"
rm -rf $INPUT_GRAPH'/GraTools-output_Og_cactus'

# Test pour la commande 'list_samples'
echo "Test pour la commande 'list_samples'..."
pytest $MD5_DIR/test_cmd.py --gfa=\"$INPUT_GRAPH\" --command_base="list_samples --save -t 6" --reference_md5_file=\"$MD5_DIR'/md5sum_list_samples.txt'\"
rm -rf $INPUT_GRAPH'/GraTools-output_Og_cactus'

# Test pour la commande 'list_chr'
echo "Test pour la commande 'list_chr'..."
pytest $MD5_DIR/test_cmd.py --gfa=\"$INPUT_GRAPH\" --command_base="list_chr --save -t 6" --reference_md5_file=\"$MD5_DIR'/md5sum_list_chr.txt'\"
rm -rf $INPUT_GRAPH'/GraTools-output_Og_cactus'

# Test pour la commande 'list_chr_full'
echo "Test pour la commande 'list_chr_full'..."
pytest $MD5_DIR/test_cmd.py --gfa=\"$INPUT_GRAPH\" --command_base="list_chr --save -t 6 --full" --reference_md5_file=\"$MD5_DIR'/md5sum_list_chr_full.txt'\"
rm -rf $INPUT_GRAPH'/GraTools-output_Og_cactus'

# Test pour la commande 'get_fasta'
echo "Test pour la commande 'extract_sub_graph'..."
pytest $MD5_DIR/test_cmd.py --gfa=\"$INPUT_GRAPH\" --command_base="extract_sub_graph -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t 6" --reference_md5_file=\"$MD5_DIR'/md5sum_extract.txt'\"
rm -rf $INPUT_GRAPH'/GraTools-output_Og_cactus'

# Test pour la commande 'get_fasta'
echo "Test pour la commande 'get_fasta'..."
pytest $MD5_DIR/test_cmd.py --gfa=\"$INPUT_GRAPH\" --command_base="get_fasta -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t 6" --reference_md5_file=\"$MD5_DIR'/md5sum_get_fasta.txt'\"


echo "Tous les tests ont été exécutés."
