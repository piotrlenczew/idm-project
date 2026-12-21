# golden_docs_hybrid_rerank_agent_qwen3.5-4b · qwen3.5:4b · 20261221-145636

## Średnie

| | pytań | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | retrieve_s | refusal_ok | citation_hit | inline_cited | latency_s | tool_calls | fragments |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **wszystkie** | 110 | **0.77** | **0.92** | **0.95** | **0.91** | **1640** | **5.82** | **0.99** | **0.97** | **0.95** | **18.87** | **1.41** | **5.38** |
| easy | 80 | 0.86 | 0.97 | 0.99 | 0.92 | 1619 | 5.83 | 1.00 | 0.99 | 0.96 | 18.18 | 1.30 | 5.06 |
| missing-semester | 50 | 0.85 | 0.95 | 0.98 | 0.95 | 1828 | 5.98 | 1.00 | 1.00 | 1.00 | 13.45 | 1.24 | 5.06 |
| mit-6-0001 | 50 | 0.69 | 0.89 | 0.92 | 0.87 | 1435 | 5.76 | 1.00 | 0.94 | 0.90 | 23.55 | 1.46 | 5.38 |
| multi | 20 | 0.40 | 0.70 | 0.80 | 0.89 | 1679 | 6.04 | 1.00 | 0.90 | 0.90 | 19.77 | 1.55 | 5.85 |
| out_of_scope | 10 | – | – | – | – | 1732 | 5.29 | 0.90 | – | – | 22.56 | 2.00 | 7.00 |

## Pytania

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | retrieve_s | refusal_ok | citation_hit | inline_cited | latency_s | tool_calls | fragments |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| missing-semester/agentic-coding.md:easy-1 | Why do most AI coding tools raise privacy concerns in their standard configuration? | 1.00 | 1.00 | 1.00 | 1.00 | 1850 | 11.29 | ✓ | ✓ | ✓ | 16.92 | 2 | 5 |
| missing-semester/agentic-coding.md:easy-2 | How do chat apps and agents handle multi-turn conversations with an LLM? | 1.00 | 1.00 | 1.00 | 1.00 | 2248 | 5.22 | ✓ | ✓ | ✓ | 17.63 | 1 | 4 |
| missing-semester/agentic-coding.md:easy-3 | What is context compaction in coding agents? | 1.00 | 1.00 | 1.00 | 1.00 | 1962 | 6.00 | ✓ | ✓ | ✓ | 16.30 | 1 | 4 |
| missing-semester/agentic-coding.md:easy-4 | What does the lecture recommend doing about the risk of AI tools making mistakes in code? | 0.00 | 0.00 | 1.00 | 0.25 | 2096 | 6.44 | ✓ | ✓ | ✓ | 17.52 | 2 | 6 |
| missing-semester/agentic-coding.md:multi-1 | What are coding agents, and which of their capabilities does the lecture suggest practicing on an unfamiliar codebase? | 0.00 | 0.50 | 0.50 | 0.50 | 1673 | 6.72 | ✓ | ✓ | ✓ | 17.37 | 2 | 6 |
| missing-semester/beyond-code.md:easy-1 | Besides coding at their own keyboard, what else takes up a sizeable chunk of an engineer's time according to the lecture? | 1.00 | 1.00 | 1.00 | 1.00 | 1559 | 4.79 | ✓ | ✓ | ✓ | 8.48 | 1 | 5 |
| missing-semester/beyond-code.md:easy-2 | Why should you disclose when AI meaningfully contributed to your work? | 1.00 | 1.00 | 1.00 | 1.00 | 1977 | 4.81 | ✓ | ✓ | ✓ | 13.45 | 1 | 4 |
| missing-semester/beyond-code.md:easy-3 | What four questions should a good README answer, and in what order? | 1.00 | 1.00 | 1.00 | 1.00 | 2039 | 6.86 | ✓ | ✓ | ✓ | 11.80 | 1 | 5 |
| missing-semester/beyond-code.md:easy-4 | Why does the lecture recommend stating your understanding first when asking a question? | 1.00 | 1.00 | 1.00 | 1.00 | 1902 | 4.59 | ✓ | ✓ | ✓ | 7.44 | 1 | 4 |
| missing-semester/beyond-code.md:multi-1 | The exercises ask you to practice creating a minimal reproducible example. Why are such examples valuable when reporting a bug? | 0.50 | 1.00 | 1.00 | 1.00 | 1907 | 6.72 | ✓ | ✓ | ✓ | 18.27 | 2 | 5 |
| missing-semester/code-quality.md:easy-1 | Give an example of a set of strings that cannot be matched by a standard regular expression. | 1.00 | 1.00 | 1.00 | 1.00 | 1589 | 6.06 | ✓ | ✓ | ✓ | 15.59 | 1 | 4 |
| missing-semester/code-quality.md:easy-2 | What is one major benefit of using a code auto-formatter? | 1.00 | 1.00 | 1.00 | 1.00 | 1909 | 5.29 | ✓ | ✓ | ✓ | 8.57 | 1 | 5 |
| missing-semester/code-quality.md:easy-3 | What approach to learning regular expressions does the lecture recommend? | 1.00 | 1.00 | 1.00 | 1.00 | 1676 | 5.16 | ✓ | ✓ | ✓ | 8.34 | 1 | 5 |
| missing-semester/code-quality.md:easy-4 | What problem do command runners like just solve in a project? | 1.00 | 1.00 | 1.00 | 1.00 | 2079 | 5.22 | ✓ | ✓ | ✓ | 14.70 | 1 | 4 |
| missing-semester/code-quality.md:multi-1 | How can regular expressions be used when running tests, and what kinds of tests does the lecture distinguish by granularity? | 0.00 | 0.50 | 1.00 | 0.50 | 1830 | 5.26 | ✓ | ✓ | ✓ | 9.60 | 1 | 5 |
| missing-semester/command-line-environment.md:easy-1 | Why are terminal multiplexers like tmux especially convenient when working with remote machines? | 1.00 | 1.00 | 1.00 | 1.00 | 1461 | 5.32 | ✓ | ✓ | ✓ | 8.78 | 1 | 4 |
| missing-semester/command-line-environment.md:easy-2 | What happens under the hood when you press Ctrl-C while a command is running in the terminal? | 1.00 | 1.00 | 1.00 | 1.00 | 2074 | 5.56 | ✓ | ✓ | ✓ | 9.11 | 1 | 4 |
| missing-semester/command-line-environment.md:easy-3 | When is it particularly useful to integrate an LLM into a shell pipeline? | 1.00 | 1.00 | 1.00 | 1.00 | 1193 | 6.89 | ✓ | ✓ | ✓ | 15.99 | 1 | 6 |
| missing-semester/command-line-environment.md:easy-4 | In the SSH exercises, how can you access a web server running on port 8888 in your VM from your local machine? | 1.00 | 1.00 | 1.00 | 1.00 | 1977 | 6.87 | ✓ | ✓ | ✓ | 12.32 | 1 | 4 |
| missing-semester/command-line-environment.md:easy-5 | What does the special `--` argument do in a command like `cmd --flag -- --notaflag`? | 1.00 | 1.00 | 1.00 | 1.00 | 1561 | 5.49 | ✓ | ✓ | ✓ | 8.92 | 1 | 5 |
| missing-semester/command-line-environment.md:multi-1 | How does shell scripting differ from most programming languages, and how do the lecture's exercises suggest making your shell environment customized and reproducible across machines? | 0.50 | 0.50 | 0.50 | 1.00 | 1821 | 5.84 | ✓ | ✓ | ✓ | 17.75 | 1 | 7 |
| missing-semester/command-line-environment.md:multi-2 | How does a command-line program report errors, both in its output streams and in its exit status, and how can the shell react to them? | 0.00 | 1.00 | 1.00 | 0.50 | 1945 | 6.13 | ✓ | ✓ | ✓ | 20.23 | 2 | 8 |
| missing-semester/course-shell.md:easy-1 | How is the Missing Semester class structured? | 1.00 | 1.00 | 1.00 | 1.00 | 2005 | 6.19 | ✓ | ✓ | ✓ | 21.22 | 1 | 5 |
| missing-semester/course-shell.md:easy-2 | What problem is the Missing Semester class trying to address? | 1.00 | 1.00 | 1.00 | 1.00 | 2050 | 6.38 | ✓ | ✓ | ✓ | 18.12 | 1 | 4 |
| missing-semester/course-shell.md:easy-3 | Why does `cd` have to be built into the shell rather than be a standalone program? | 1.00 | 1.00 | 1.00 | 1.00 | 1678 | 5.68 | ✓ | ✓ | ✓ | 15.49 | 2 | 6 |
| missing-semester/course-shell.md:easy-4 | What will the lecture following the shell introduction cover? | 1.00 | 1.00 | 1.00 | 1.00 | 1382 | 5.45 | ✓ | ✓ | ✓ | 8.66 | 1 | 5 |
| missing-semester/course-shell.md:easy-5 | What is the difference between absolute and relative paths in the shell? | 1.00 | 1.00 | 1.00 | 1.00 | 2179 | 5.69 | ✓ | ✓ | ✓ | 10.16 | 1 | 4 |
| missing-semester/course-shell.md:multi-1 | Why does the course focus on bash rather than other shells, and what does `set -euo pipefail` do in a bash script? | 0.50 | 1.00 | 1.00 | 1.00 | 1858 | 5.96 | ✓ | ✓ | ✓ | 11.08 | 1 | 5 |
| missing-semester/debugging-profiling.md:easy-1 | How can you find out which process is using a given network port, e.g., 8080? | 1.00 | 1.00 | 1.00 | 1.00 | 1648 | 5.92 | ✓ | ✓ | ✓ | 9.63 | 1 | 5 |
| missing-semester/debugging-profiling.md:easy-2 | Why should you use profilers instead of optimizing code up front? | 1.00 | 1.00 | 1.00 | 1.00 | 1653 | 5.57 | ✓ | ✓ | ✓ | 10.01 | 2 | 6 |
| missing-semester/debugging-profiling.md:easy-3 | What limitations should you keep in mind when using LLMs for debugging? | 1.00 | 1.00 | 1.00 | 1.00 | 1813 | 7.15 | ✓ | ✓ | ✓ | 19.39 | 1 | 4 |
| missing-semester/debugging-profiling.md:easy-4 | What does Valgrind's massif tool help you find? | 1.00 | 1.00 | 1.00 | 1.00 | 1606 | 5.58 | ✓ | ✓ | ✓ | 15.67 | 1 | 5 |
| missing-semester/debugging-profiling.md:easy-5 | What kinds of memory errors does AddressSanitizer (ASan) detect? | 1.00 | 1.00 | 1.00 | 1.00 | 2052 | 5.96 | ✓ | ✓ | ✓ | 9.82 | 1 | 4 |
| missing-semester/debugging-profiling.md:multi-1 | How should you format debug print/log output so it is useful later, and what does the merge sort exercise suggest using instead of prints to find the bug? | 0.50 | 1.00 | 1.00 | 1.00 | 2015 | 6.35 | ✓ | ✓ | ✓ | 19.18 | 2 | 6 |
| missing-semester/development-environment.md:easy-1 | How do you enter and leave Insert mode in Vim? | 1.00 | 1.00 | 1.00 | 1.00 | 1485 | 6.17 | ✓ | ✓ | ✓ | 9.37 | 1 | 5 |
| missing-semester/development-environment.md:easy-2 | How does inline chat differ from AI autocomplete? | 1.00 | 1.00 | 1.00 | 1.00 | 2029 | 6.50 | ✓ | ✓ | ✓ | 11.24 | 2 | 6 |
| missing-semester/development-environment.md:easy-3 | How do you undo and redo changes in Vim? | 1.00 | 1.00 | 1.00 | 1.00 | 1543 | 5.46 | ✓ | ✓ | ✓ | 15.19 | 2 | 6 |
| missing-semester/development-environment.md:easy-4 | Which AI IDEs does the lecture recommend, and who can use GitHub Copilot for free? | 1.00 | 1.00 | 1.00 | 1.00 | 1543 | 5.09 | ✓ | ✓ | ✓ | 9.29 | 1 | 5 |
| missing-semester/development-environment.md:multi-1 | What is a key limitation of AI autocomplete, and how does the fizz buzz example use Vim to fix code that is not at the cursor, e.g., the missing call to `main`? | 0.50 | 1.00 | 1.00 | 1.00 | 1984 | 7.89 | ✓ | ✓ | ✓ | 13.92 | 2 | 6 |
| missing-semester/shipping-code.md:easy-1 | What does the Python version specifier `~=2.1.0` mean? | 1.00 | 1.00 | 1.00 | 1.00 | 1772 | 5.79 | ✓ | ✓ | ✓ | 9.01 | 0 | 4 |
| missing-semester/shipping-code.md:easy-2 | What is "dependency hell", and how can virtual environments help with it? | 1.00 | 1.00 | 1.00 | 1.00 | 1815 | 5.42 | ✓ | ✓ | ✓ | 14.31 | 1 | 6 |
| missing-semester/shipping-code.md:easy-3 | What does "shipping code" mean according to the lecture? | 1.00 | 1.00 | 1.00 | 1.00 | 1807 | 6.63 | ✓ | ✓ | ✓ | 16.98 | 1 | 4 |
| missing-semester/shipping-code.md:easy-4 | What is the main difference between virtual machines and containers? | 1.00 | 1.00 | 1.00 | 1.00 | 1972 | 5.13 | ✓ | ✓ | ✓ | 10.06 | 1 | 5 |
| missing-semester/shipping-code.md:easy-5 | What is a Python wheel and what does it contain? | 1.00 | 1.00 | 1.00 | 1.00 | 1697 | 5.49 | ✓ | ✓ | ✓ | 11.36 | 1 | 4 |
| missing-semester/shipping-code.md:multi-1 | One exercise asks you to create and inspect a lockfile. What is a lock file, and why are exact pins appropriate for applications but not for libraries? | 0.50 | 1.00 | 1.00 | 1.00 | 1976 | 5.30 | ✓ | ✓ | ✓ | 17.95 | 2 | 5 |
| missing-semester/version-control.md:easy-1 | What is the difference between `git fetch` and `git pull`? | 1.00 | 1.00 | 1.00 | 1.00 | 1977 | 5.41 | ✓ | ✓ | ✓ | 8.71 | 1 | 5 |
| missing-semester/version-control.md:easy-2 | What types of objects does Git store, and how are they addressed? | 1.00 | 1.00 | 1.00 | 1.00 | 2058 | 6.57 | ✓ | ✓ | ✓ | 16.51 | 1 | 5 |
| missing-semester/version-control.md:easy-3 | How do version control systems track changes to a folder? | 1.00 | 1.00 | 1.00 | 1.00 | 1763 | 6.24 | ✓ | ✓ | ✓ | 17.48 | 2 | 7 |
| missing-semester/version-control.md:easy-4 | Which resource does the lecture highly recommend for learning to use Git proficiently, and which chapters should you read? | 1.00 | 1.00 | 1.00 | 1.00 | 1565 | 5.20 | ✓ | ✓ | ✓ | 9.97 | 1 | 5 |
| missing-semester/version-control.md:multi-1 | In the merge conflict exercise you create branches `salty` and `sweet`. What is a branch name like `master` in Git's data model, and how does it differ from a commit object? | 0.50 | 1.00 | 1.00 | 1.00 | 2132 | 6.22 | ✓ | ✓ | ✓ | 17.62 | 1 | 7 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-1 | What is the collaboration policy for problem sets in MIT 6.0001? | 1.00 | 1.00 | 1.00 | 1.00 | 1528 | 4.07 | ✓ | ✓ | ✓ | 7.49 | 1 | 4 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-2 | What can happen when a program has no semantic errors but means something different than the programmer intended? | 1.00 | 1.00 | 1.00 | 1.00 | 1220 | 6.70 | ✓ | ✓ | ✓ | 17.02 | 1 | 4 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-3 | What is the difference between scalar and non-scalar objects? | 1.00 | 1.00 | 1.00 | 1.00 | 1194 | 5.58 | ✓ | ✓ | ✓ | 22.56 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:multi-1 | Which topics does MIT 6.0001 Lecture 1 cover, and what is an example of a static semantic error in a programming language? | 0.50 | 0.50 | 0.50 | 1.00 | 1461 | 7.45 | ✓ | ✓ | ✓ | 19.75 | 1 | 6 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-1 | What complexity classes do loops and nested loops typically give rise to? | 1.00 | 1.00 | 1.00 | 1.00 | 946 | 6.90 | ✓ | ✓ | ✓ | 10.23 | 0 | 4 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-2 | What happens to lower-order terms when adding complexities? | 0.00 | 1.00 | 1.00 | 0.33 | 935 | 6.45 | ✓ | ✓ | ✗ | 18.16 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-3 | What complexity does finding out if a list is a subset of another list have? | 1.00 | 1.00 | 1.00 | 1.00 | 1304 | 8.39 | ✓ | ✓ | ✓ | 20.48 | 1 | 6 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-4 | What are the problems when trying to understand the efficiency of a program? | 1.00 | 1.00 | 1.00 | 1.00 | 1917 | 13.56 | ✓ | ✓ | ✓ | 17.62 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:multi-1 | Provide me the complexities that are lower than the complexity of finding an intersection of two lists. | 0.00 | 0.00 | 0.50 | 0.25 | 1241 | 7.86 | ✓ | ✓ | ✓ | 60.48 | 2 | 7 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-1 | What game was given as example of exponential complexity? | 1.00 | 1.00 | 1.00 | 1.00 | 1574 | 7.66 | ✓ | ✓ | ✓ | 20.07 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-2 | Give me the complexity classes in order from lowest to highest. | 0.00 | 0.00 | 0.00 | 0.00 | 1499 | 6.10 | ✓ | ✗ | ✗ | 18.76 | 1 | 4 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-3 | What is the third step of bisection algorithm? | 1.00 | 1.00 | 1.00 | 1.00 | 1519 | 5.09 | ✓ | ✓ | ✗ | 8.62 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-4 | When can a loop be of constant complexity? | 1.00 | 1.00 | 1.00 | 1.00 | 1113 | 6.42 | ✓ | ✓ | ✓ | 15.31 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:multi-1 | The lecture says that quadratic complexity often arises from recursive function calls. Does recursive Fibonacci have that complexity? | 0.50 | 1.00 | 1.00 | 1.00 | 1000 | 6.65 | ✓ | ✗ | ✓ | 11.18 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-1 | How does monkey sort attempt to sort a collection of elements? | 1.00 | 1.00 | 1.00 | 1.00 | 1278 | 5.62 | ✓ | ✓ | ✓ | 15.86 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-2 | When is using binary search is a better approach than linear search? | 1.00 | 1.00 | 1.00 | 1.00 | 1250 | 5.27 | ✓ | ✓ | ✓ | 21.07 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-3 | What is the stop condition of bubble sort? | 1.00 | 1.00 | 1.00 | 1.00 | 1228 | 7.04 | ✓ | ✓ | ✓ | 8.24 | 1 | 4 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-4 | What are the three A's of computational thinking? | 1.00 | 1.00 | 1.00 | 1.00 | 1793 | 5.92 | ✓ | ✓ | ✓ | 8.81 | 0 | 4 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:multi-1 | What approach to solving a problem is shared by both bisection search and merge sort? | 0.50 | 0.50 | 1.00 | 1.00 | 1401 | 3.93 | ✓ | ✓ | ✗ | 14.72 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-1 | When does Python execute the expressions inside an if block? | 1.00 | 1.00 | 1.00 | 1.00 | 1294 | 5.66 | ✓ | ✓ | ✓ | 15.18 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-2 | Is it always possible to use while loop instead of for loop? | 1.00 | 1.00 | 1.00 | 1.00 | 1313 | 4.70 | ✓ | ✓ | ✓ | 13.47 | 2 | 5 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-3 | What happens with the value in for loop every iteration? | 0.00 | 1.00 | 1.00 | 0.50 | 1280 | 5.52 | ✓ | ✓ | ✓ | 15.40 | 2 | 5 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:multi-1 | How does Python know which statements belong to a block of code, and what is the body of the for loop that prints numbers from 0 to 4 in the lecture's example? | 0.50 | 0.50 | 1.00 | 1.00 | 1555 | 6.20 | ✓ | ✓ | ✓ | 17.55 | 2 | 8 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-1 | How to create a reverse of a string using slicing? | 1.00 | 1.00 | 1.00 | 1.00 | 1902 | 6.47 | ✓ | ✓ | ✓ | 10.81 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-2 | Is there a difference between using big and small letters in strings? | 0.00 | 1.00 | 1.00 | 0.50 | 1514 | 6.22 | ✓ | ✓ | ✓ | 16.22 | 2 | 7 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-3 | What fraction of the original search space is still considered after second guess in bisection search? | 1.00 | 1.00 | 1.00 | 1.00 | 1869 | 5.34 | ✓ | ✓ | ✓ | 16.38 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-1 | What can we use to hide implementation details of a piece of code? | 1.00 | 1.00 | 1.00 | 1.00 | 1354 | 4.43 | ✓ | ✓ | ✓ | 16.64 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-2 | What can a function have? | 1.00 | 1.00 | 1.00 | 1.00 | 1626 | 4.69 | ✓ | ✓ | ✓ | 13.43 | 1 | 6 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-3 | What happens to code after return statement in function? | 1.00 | 1.00 | 1.00 | 1.00 | 1561 | 5.75 | ✓ | ✓ | ✓ | 14.02 | 1 | 4 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:multi-1 | What two ideas are explained in the slides using projector example? | 0.50 | 1.00 | 1.00 | 1.00 | 1411 | 4.20 | ✓ | ✓ | ✗ | 15.67 | 1 | 4 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-1 | Does sorted(x) mutate x? | 0.00 | 1.00 | 1.00 | 0.50 | 1180 | 3.73 | ✓ | ✓ | ✓ | 7.13 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-2 | Is mutating a list inside a for loop that iterates over it always a good idea? | 1.00 | 1.00 | 1.00 | 1.00 | 1418 | 5.72 | ✓ | ✓ | ✓ | 283 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-3 | Is it possible to iterate over tuples? | 1.00 | 1.00 | 1.00 | 1.00 | 1280 | 5.00 | ✓ | ✓ | ✓ | 15.23 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-1 | What error is raised when we use not existing key in dictionary lookup? | 1.00 | 1.00 | 1.00 | 1.00 | 1542 | 5.99 | ✓ | ✓ | ✓ | 48.95 | 1 | 6 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-2 | What does recursion do to the problem? | 0.00 | 1.00 | 1.00 | 0.50 | 1309 | 4.64 | ✓ | ✓ | ✓ | 16.59 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-3 | Is recursion always faster then iteration? | 1.00 | 1.00 | 1.00 | 1.00 | 1071 | 4.18 | ✓ | ✓ | ✓ | 16.69 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-4 | What is the formula for a sum of numbers from 0 to n? | 0.00 | 1.00 | 1.00 | 0.50 | 1407 | 6.31 | ✓ | ✓ | ✓ | 20.59 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:multi-1 | In the example of recursive multiplication that is used for explaining the relevance of induction in coding the addition step guarantees correctness for size b. What plays that role in recursive factorial? | 0.50 | 0.50 | 0.50 | 1.00 | 1694 | 5.52 | ✓ | ✗ | ✓ | 29.20 | 2 | 5 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-1 | How to catch different exceptions separately? | 1.00 | 1.00 | 1.00 | 1.00 | 1458 | 5.35 | ✓ | ✓ | ✓ | 18.40 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-2 | What error is raised when assumptions are not met in assert statement? | 1.00 | 1.00 | 1.00 | 1.00 | 1278 | 5.26 | ✓ | ✓ | ✓ | 9.28 | 0 | 4 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-3 | How tests are designed when using glass box approach? | 0.00 | 1.00 | 1.00 | 0.50 | 1622 | 4.33 | ✓ | ✓ | ✓ | 22.04 | 2 | 4 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:multi-1 | What should my function do when the user passes bad input, and why not just return an error value? | 0.50 | 0.50 | 0.50 | 1.00 | 1460 | 5.66 | ✓ | ✓ | ✓ | 21.79 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-1 | What are the two ways of using a class method with parameter "self"? | 0.00 | 1.00 | 1.00 | 0.50 | 1673 | 5.24 | ✓ | ✓ | ✓ | 20.07 | 1 | 4 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-2 | What will happen to an object when it is no longer accesible? | 1.00 | 1.00 | 1.00 | 1.00 | 1556 | 5.42 | ✓ | ✓ | ✓ | 21.75 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-3 | What attributes did fractions class example have? | 0.00 | 1.00 | 1.00 | 0.50 | 1513 | 5.23 | ✓ | ✓ | ✓ | 17.59 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:multi-1 | What are the two parts of an object's data abstraction, and what are they for a Python list? | 0.50 | 0.50 | 0.50 | 1.00 | 1582 | 5.39 | ✓ | ✓ | ✓ | 24.76 | 2 | 7 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-1 | What happens if you try to create an attribute for a class instance outside of class definition? | 1.00 | 1.00 | 1.00 | 1.00 | 1833 | 5.16 | ✓ | ✓ | ✓ | 25.07 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-2 | What does a class that inherits get? | 1.00 | 1.00 | 1.00 | 1.00 | 1563 | 4.47 | ✓ | ✓ | ✓ | 20.67 | 2 | 6 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-3 | What notation is used to get class attributes? | 1.00 | 1.00 | 1.00 | 1.00 | 1579 | 4.20 | ✓ | ✓ | ✓ | 20.32 | 1 | 5 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:multi-1 | Values of what kind of attributes change and of what kind do not change between two instances of the same class? | 0.50 | 0.50 | 0.50 | 1.00 | 1631 | 5.48 | ✓ | ✓ | ✓ | 17.39 | 1 | 4 |
| out_of_scope-1 | Who is the president of Peru? | – | – | – | – | 1798 | 4.91 | ✓ | – | – | 21.57 | 2 | 9 |
| out_of_scope-2 | What is the difference between == and === in JavaScript? | – | – | – | – | 1087 | 5.35 | ✓ | – | – | 22.85 | 2 | 6 |
| out_of_scope-3 | What is a nullptr? | – | – | – | – | 1436 | 5.24 | ✓ | – | – | 17.70 | 2 | 7 |
| out_of_scope-4 | What is pydantic library for? | – | – | – | – | 2078 | 6.71 | ✗ | – | – | 34.16 | 2 | 7 |
| out_of_scope-5 | Who invented steam engine? | – | – | – | – | 2217 | 5.16 | ✓ | – | – | 19.86 | 2 | 7 |
| out_of_scope-6 | What is the pivot for in quicksort? | – | – | – | – | 1394 | 5.00 | ✓ | – | – | 22.97 | 2 | 6 |
| out_of_scope-7 | What does git cherry-pick do? | – | – | – | – | 2068 | 5.49 | ✓ | – | – | 18.14 | 2 | 6 |
| out_of_scope-8 | What does HTTP status code 429 mean? | – | – | – | – | 1588 | 4.84 | ✓ | – | – | 25.85 | 2 | 7 |
| out_of_scope-9 | Which command displays the current Kubernetes pods? | – | – | – | – | 1869 | 4.34 | ✓ | – | – | 23.11 | 2 | 9 |
| out_of_scope-10 | How do you undo the last Git commit while keeping the changes staged? | – | – | – | – | 1787 | 5.87 | ✓ | – | – | 19.36 | 2 | 6 |
