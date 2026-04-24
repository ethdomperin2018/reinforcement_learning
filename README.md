# Multi-Agent Web Agent

## Install

```bash
conda create -n web python=3.9
conda activate web
pip install -r requirements.txt
cd wob
pip install -e .
```

## Run

Here are example commands. For the complete list of arguments, please refer to the code.

Run `book-flight` with exemplar decomposition:

```bash
cd wob
python main.py --env_name book-flight --num_episodes 50 --exemplar_decomposition \
  --max_steps 2 --headless --web_link "https://www.google.com/travel/flights" \
  --task "Book the cheapest round trip flight from: London to: Jeddah departing on 10/09/2023 and returning on 10/19/2023" \
  --env_name book-flight --exemplar_decomposition
```

