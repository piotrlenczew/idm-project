# golden_docs_hybrid_rerank_qwen3.5-4b · qwen3.5:4b · 20261221-141021

## Średnie

| | pytań | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | retrieve_s | refusal_ok | citation_hit | inline_cited | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **wszystkie** | 110 | **0.77** | **0.92** | **0.95** | **0.91** | **1640** | **6.27** | **0.98** | **0.95** | **0.95** | **13.25** |
| easy | 80 | 0.86 | 0.97 | 0.99 | 0.92 | 1619 | 6.40 | 1.00 | 0.96 | 0.95 | 14.29 |
| missing-semester | 50 | 0.85 | 0.95 | 0.98 | 0.95 | 1828 | 6.79 | 1.00 | 0.98 | 0.98 | 11.20 |
| mit-6-0001 | 50 | 0.69 | 0.89 | 0.92 | 0.87 | 1435 | 5.87 | 0.98 | 0.92 | 0.92 | 15.40 |
| multi | 20 | 0.40 | 0.70 | 0.80 | 0.89 | 1679 | 6.06 | 0.95 | 0.90 | 0.95 | 9.36 |
| out_of_scope | 10 | – | – | – | – | 1732 | 5.68 | 0.90 | – | – | 12.73 |

## Pytania

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | retrieve_s | refusal_ok | citation_hit | inline_cited | latency_s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| missing-semester/agentic-coding.md:easy-1 | Why do most AI coding tools raise privacy concerns in their standard configuration? | 1.00 | 1.00 | 1.00 | 1.00 | 1850 | 26.15 | ✓ | ✓ | ✓ | 37.83 |
| missing-semester/agentic-coding.md:easy-2 | How do chat apps and agents handle multi-turn conversations with an LLM? | 1.00 | 1.00 | 1.00 | 1.00 | 2248 | 11.32 | ✓ | ✓ | ✓ | 9.90 |
| missing-semester/agentic-coding.md:easy-3 | What is context compaction in coding agents? | 1.00 | 1.00 | 1.00 | 1.00 | 1962 | 6.47 | ✓ | ✓ | ✓ | 8.92 |
| missing-semester/agentic-coding.md:easy-4 | What does the lecture recommend doing about the risk of AI tools making mistakes in code? | 0.00 | 0.00 | 1.00 | 0.25 | 2096 | 6.63 | ✓ | ✓ | ✓ | 10.19 |
| missing-semester/agentic-coding.md:multi-1 | What are coding agents, and which of their capabilities does the lecture suggest practicing on an unfamiliar codebase? | 0.00 | 0.50 | 0.50 | 0.50 | 1673 | 7.02 | ✓ | ✓ | ✓ | 10.02 |
| missing-semester/beyond-code.md:easy-1 | Besides coding at their own keyboard, what else takes up a sizeable chunk of an engineer's time according to the lecture? | 1.00 | 1.00 | 1.00 | 1.00 | 1559 | 5.05 | ✓ | ✓ | ✓ | 6.33 |
| missing-semester/beyond-code.md:easy-2 | Why should you disclose when AI meaningfully contributed to your work? | 1.00 | 1.00 | 1.00 | 1.00 | 1977 | 4.80 | ✓ | ✓ | ✓ | 6.92 |
| missing-semester/beyond-code.md:easy-3 | What four questions should a good README answer, and in what order? | 1.00 | 1.00 | 1.00 | 1.00 | 2039 | 6.98 | ✓ | ✓ | ✓ | 9.73 |
| missing-semester/beyond-code.md:easy-4 | Why does the lecture recommend stating your understanding first when asking a question? | 1.00 | 1.00 | 1.00 | 1.00 | 1902 | 4.56 | ✓ | ✓ | ✓ | 6.41 |
| missing-semester/beyond-code.md:multi-1 | The exercises ask you to practice creating a minimal reproducible example. Why are such examples valuable when reporting a bug? | 0.50 | 1.00 | 1.00 | 1.00 | 1907 | 7.24 | ✓ | ✓ | ✓ | 10.69 |
| missing-semester/code-quality.md:easy-1 | Give an example of a set of strings that cannot be matched by a standard regular expression. | 1.00 | 1.00 | 1.00 | 1.00 | 1589 | 6.23 | ✓ | ✓ | ✓ | 8.62 |
| missing-semester/code-quality.md:easy-2 | What is one major benefit of using a code auto-formatter? | 1.00 | 1.00 | 1.00 | 1.00 | 1909 | 5.52 | ✓ | ✓ | ✓ | 7.83 |
| missing-semester/code-quality.md:easy-3 | What approach to learning regular expressions does the lecture recommend? | 1.00 | 1.00 | 1.00 | 1.00 | 1676 | 5.10 | ✓ | ✓ | ✓ | 7.39 |
| missing-semester/code-quality.md:easy-4 | What problem do command runners like just solve in a project? | 1.00 | 1.00 | 1.00 | 1.00 | 2079 | 5.62 | ✓ | ✓ | ✓ | 8.47 |
| missing-semester/code-quality.md:multi-1 | How can regular expressions be used when running tests, and what kinds of tests does the lecture distinguish by granularity? | 0.00 | 0.50 | 1.00 | 0.50 | 1830 | 5.42 | ✓ | ✓ | ✓ | 8.91 |
| missing-semester/command-line-environment.md:easy-1 | Why are terminal multiplexers like tmux especially convenient when working with remote machines? | 1.00 | 1.00 | 1.00 | 1.00 | 1461 | 5.64 | ✓ | ✓ | ✓ | 7.72 |
| missing-semester/command-line-environment.md:easy-2 | What happens under the hood when you press Ctrl-C while a command is running in the terminal? | 1.00 | 1.00 | 1.00 | 1.00 | 2074 | 5.67 | ✓ | ✓ | ✓ | 8.23 |
| missing-semester/command-line-environment.md:easy-3 | When is it particularly useful to integrate an LLM into a shell pipeline? | 1.00 | 1.00 | 1.00 | 1.00 | 1193 | 7.18 | ✓ | ✓ | ✓ | 9.02 |
| missing-semester/command-line-environment.md:easy-4 | In the SSH exercises, how can you access a web server running on port 8888 in your VM from your local machine? | 1.00 | 1.00 | 1.00 | 1.00 | 1977 | 5.93 | ✓ | ✓ | ✓ | 10.05 |
| missing-semester/command-line-environment.md:easy-5 | What does the special `--` argument do in a command like `cmd --flag -- --notaflag`? | 1.00 | 1.00 | 1.00 | 1.00 | 1561 | 5.22 | ✓ | ✓ | ✓ | 7.67 |
| missing-semester/command-line-environment.md:multi-1 | How does shell scripting differ from most programming languages, and how do the lecture's exercises suggest making your shell environment customized and reproducible across machines? | 0.50 | 0.50 | 0.50 | 1.00 | 1821 | 5.60 | ✓ | ✓ | ✓ | 8.67 |
| missing-semester/command-line-environment.md:multi-2 | How does a command-line program report errors, both in its output streams and in its exit status, and how can the shell react to them? | 0.00 | 1.00 | 1.00 | 0.50 | 1945 | 6.04 | ✓ | ✓ | ✓ | 10.50 |
| missing-semester/course-shell.md:easy-1 | How is the Missing Semester class structured? | 1.00 | 1.00 | 1.00 | 1.00 | 2005 | 6.59 | ✓ | ✓ | ✓ | 10.90 |
| missing-semester/course-shell.md:easy-2 | What problem is the Missing Semester class trying to address? | 1.00 | 1.00 | 1.00 | 1.00 | 2050 | 6.36 | ✓ | ✓ | ✓ | 9.45 |
| missing-semester/course-shell.md:easy-3 | Why does `cd` have to be built into the shell rather than be a standalone program? | 1.00 | 1.00 | 1.00 | 1.00 | 1678 | 5.41 | ✓ | ✓ | ✓ | 8.27 |
| missing-semester/course-shell.md:easy-4 | What will the lecture following the shell introduction cover? | 1.00 | 1.00 | 1.00 | 1.00 | 1382 | 5.26 | ✓ | ✓ | ✓ | 7.61 |
| missing-semester/course-shell.md:easy-5 | What is the difference between absolute and relative paths in the shell? | 1.00 | 1.00 | 1.00 | 1.00 | 2179 | 5.48 | ✓ | ✓ | ✓ | 8.42 |
| missing-semester/course-shell.md:multi-1 | Why does the course focus on bash rather than other shells, and what does `set -euo pipefail` do in a bash script? | 0.50 | 1.00 | 1.00 | 1.00 | 1858 | 5.85 | ✓ | ✓ | ✓ | 9.92 |
| missing-semester/debugging-profiling.md:easy-1 | How can you find out which process is using a given network port, e.g., 8080? | 1.00 | 1.00 | 1.00 | 1.00 | 1648 | 11.48 | ✓ | ✓ | ✓ | 10.86 |
| missing-semester/debugging-profiling.md:easy-2 | Why should you use profilers instead of optimizing code up front? | 1.00 | 1.00 | 1.00 | 1.00 | 1653 | 6.54 | ✓ | ✓ | ✓ | 36.63 |
| missing-semester/debugging-profiling.md:easy-3 | What limitations should you keep in mind when using LLMs for debugging? | 1.00 | 1.00 | 1.00 | 1.00 | 1813 | 9.90 | ✓ | ✓ | ✓ | 11.08 |
| missing-semester/debugging-profiling.md:easy-4 | What does Valgrind's massif tool help you find? | 1.00 | 1.00 | 1.00 | 1.00 | 1606 | 5.40 | ✓ | ✓ | ✓ | 7.15 |
| missing-semester/debugging-profiling.md:easy-5 | What kinds of memory errors does AddressSanitizer (ASan) detect? | 1.00 | 1.00 | 1.00 | 1.00 | 2052 | 6.01 | ✓ | ✓ | ✓ | 8.65 |
| missing-semester/debugging-profiling.md:multi-1 | How should you format debug print/log output so it is useful later, and what does the merge sort exercise suggest using instead of prints to find the bug? | 0.50 | 1.00 | 1.00 | 1.00 | 2015 | 6.48 | ✓ | ✓ | ✓ | 9.66 |
| missing-semester/development-environment.md:easy-1 | How do you enter and leave Insert mode in Vim? | 1.00 | 1.00 | 1.00 | 1.00 | 1485 | 5.75 | ✓ | ✗ | ✓ | 7.90 |
| missing-semester/development-environment.md:easy-2 | How does inline chat differ from AI autocomplete? | 1.00 | 1.00 | 1.00 | 1.00 | 2029 | 6.96 | ✓ | ✓ | ✓ | 9.63 |
| missing-semester/development-environment.md:easy-3 | How do you undo and redo changes in Vim? | 1.00 | 1.00 | 1.00 | 1.00 | 1543 | 5.33 | ✓ | ✓ | ✗ | 7.56 |
| missing-semester/development-environment.md:easy-4 | Which AI IDEs does the lecture recommend, and who can use GitHub Copilot for free? | 1.00 | 1.00 | 1.00 | 1.00 | 1543 | 5.54 | ✓ | ✓ | ✓ | 7.87 |
| missing-semester/development-environment.md:multi-1 | What is a key limitation of AI autocomplete, and how does the fizz buzz example use Vim to fix code that is not at the cursor, e.g., the missing call to `main`? | 0.50 | 1.00 | 1.00 | 1.00 | 1984 | 8.22 | ✓ | ✓ | ✓ | 11.48 |
| missing-semester/shipping-code.md:easy-1 | What does the Python version specifier `~=2.1.0` mean? | 1.00 | 1.00 | 1.00 | 1.00 | 1772 | 6.35 | ✓ | ✓ | ✓ | 9.59 |
| missing-semester/shipping-code.md:easy-2 | What is "dependency hell", and how can virtual environments help with it? | 1.00 | 1.00 | 1.00 | 1.00 | 1815 | 5.60 | ✓ | ✓ | ✓ | 40.62 |
| missing-semester/shipping-code.md:easy-3 | What does "shipping code" mean according to the lecture? | 1.00 | 1.00 | 1.00 | 1.00 | 1807 | 6.62 | ✓ | ✓ | ✓ | 10.52 |
| missing-semester/shipping-code.md:easy-4 | What is the main difference between virtual machines and containers? | 1.00 | 1.00 | 1.00 | 1.00 | 1972 | 7.22 | ✓ | ✓ | ✓ | 34.84 |
| missing-semester/shipping-code.md:easy-5 | What is a Python wheel and what does it contain? | 1.00 | 1.00 | 1.00 | 1.00 | 1697 | 8.60 | ✓ | ✓ | ✓ | 10.48 |
| missing-semester/shipping-code.md:multi-1 | One exercise asks you to create and inspect a lockfile. What is a lock file, and why are exact pins appropriate for applications but not for libraries? | 0.50 | 1.00 | 1.00 | 1.00 | 1976 | 5.78 | ✓ | ✓ | ✓ | 9.16 |
| missing-semester/version-control.md:easy-1 | What is the difference between `git fetch` and `git pull`? | 1.00 | 1.00 | 1.00 | 1.00 | 1977 | 5.77 | ✓ | ✓ | ✓ | 7.53 |
| missing-semester/version-control.md:easy-2 | What types of objects does Git store, and how are they addressed? | 1.00 | 1.00 | 1.00 | 1.00 | 2058 | 7.12 | ✓ | ✓ | ✓ | 8.78 |
| missing-semester/version-control.md:easy-3 | How do version control systems track changes to a folder? | 1.00 | 1.00 | 1.00 | 1.00 | 1763 | 6.28 | ✓ | ✓ | ✓ | 8.44 |
| missing-semester/version-control.md:easy-4 | Which resource does the lecture highly recommend for learning to use Git proficiently, and which chapters should you read? | 1.00 | 1.00 | 1.00 | 1.00 | 1565 | 5.78 | ✓ | ✓ | ✓ | 7.90 |
| missing-semester/version-control.md:multi-1 | In the merge conflict exercise you create branches `salty` and `sweet`. What is a branch name like `master` in Git's data model, and how does it differ from a commit object? | 0.50 | 1.00 | 1.00 | 1.00 | 2132 | 6.34 | ✓ | ✓ | ✓ | 9.30 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-1 | What is the collaboration policy for problem sets in MIT 6.0001? | 1.00 | 1.00 | 1.00 | 1.00 | 1528 | 4.23 | ✓ | ✓ | ✓ | 6.70 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-2 | What can happen when a program has no semantic errors but means something different than the programmer intended? | 1.00 | 1.00 | 1.00 | 1.00 | 1220 | 6.69 | ✓ | ✓ | ✓ | 8.15 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-3 | What is the difference between scalar and non-scalar objects? | 1.00 | 1.00 | 1.00 | 1.00 | 1194 | 5.58 | ✓ | ✓ | ✓ | 7.76 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:multi-1 | Which topics does MIT 6.0001 Lecture 1 cover, and what is an example of a static semantic error in a programming language? | 0.50 | 0.50 | 0.50 | 1.00 | 1461 | 6.30 | ✓ | ✓ | ✓ | 9.94 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-1 | What complexity classes do loops and nested loops typically give rise to? | 1.00 | 1.00 | 1.00 | 1.00 | 946 | 6.51 | ✓ | ✓ | ✓ | 9.92 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-2 | What happens to lower-order terms when adding complexities? | 0.00 | 1.00 | 1.00 | 0.33 | 935 | 6.22 | ✓ | ✓ | ✓ | 8.43 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-3 | What complexity does finding out if a list is a subset of another list have? | 1.00 | 1.00 | 1.00 | 1.00 | 1304 | 8.21 | ✓ | ✓ | ✓ | 10.89 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-4 | What are the problems when trying to understand the efficiency of a program? | 1.00 | 1.00 | 1.00 | 1.00 | 1917 | 4.69 | ✓ | ✓ | ✓ | 8.30 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:multi-1 | Provide me the complexities that are lower than the complexity of finding an intersection of two lists. | 0.00 | 0.00 | 0.50 | 0.25 | 1241 | 7.00 | ✓ | ✓ | ✓ | 11.90 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-1 | What game was given as example of exponential complexity? | 1.00 | 1.00 | 1.00 | 1.00 | 1574 | 7.64 | ✓ | ✓ | ✓ | 9.83 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-2 | Give me the complexity classes in order from lowest to highest. | 0.00 | 0.00 | 0.00 | 0.00 | 1499 | 6.71 | ✓ | ✗ | ✗ | 11.53 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-3 | What is the third step of bisection algorithm? | 1.00 | 1.00 | 1.00 | 1.00 | 1519 | 7.31 | ✓ | ✓ | ✗ | 39.23 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-4 | When can a loop be of constant complexity? | 1.00 | 1.00 | 1.00 | 1.00 | 1113 | 8.87 | ✓ | ✓ | ✓ | 9.08 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:multi-1 | The lecture says that quadratic complexity often arises from recursive function calls. Does recursive Fibonacci have that complexity? | 0.50 | 1.00 | 1.00 | 1.00 | 1000 | 6.98 | ✓ | ✗ | ✓ | 8.40 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-1 | How does monkey sort attempt to sort a collection of elements? | 1.00 | 1.00 | 1.00 | 1.00 | 1278 | 5.18 | ✓ | ✓ | ✓ | 9.23 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-2 | When is using binary search is a better approach than linear search? | 1.00 | 1.00 | 1.00 | 1.00 | 1250 | 5.36 | ✓ | ✓ | ✓ | 9.46 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-3 | What is the stop condition of bubble sort? | 1.00 | 1.00 | 1.00 | 1.00 | 1228 | 3.89 | ✓ | ✓ | ✓ | 5.72 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-4 | What are the three A's of computational thinking? | 1.00 | 1.00 | 1.00 | 1.00 | 1793 | 5.59 | ✓ | ✓ | ✓ | 7.48 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:multi-1 | What approach to solving a problem is shared by both bisection search and merge sort? | 0.50 | 0.50 | 1.00 | 1.00 | 1401 | 3.98 | ✗ | ✗ | ✗ | 7.04 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-1 | When does Python execute the expressions inside an if block? | 1.00 | 1.00 | 1.00 | 1.00 | 1294 | 5.35 | ✓ | ✓ | ✓ | 7.28 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-2 | Is it always possible to use while loop instead of for loop? | 1.00 | 1.00 | 1.00 | 1.00 | 1313 | 4.85 | ✓ | ✓ | ✓ | 6.65 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-3 | What happens with the value in for loop every iteration? | 0.00 | 1.00 | 1.00 | 0.50 | 1280 | 5.93 | ✓ | ✓ | ✓ | 7.69 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:multi-1 | How does Python know which statements belong to a block of code, and what is the body of the for loop that prints numbers from 0 to 4 in the lecture's example? | 0.50 | 0.50 | 1.00 | 1.00 | 1555 | 6.35 | ✓ | ✓ | ✓ | 8.84 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-1 | How to create a reverse of a string using slicing? | 1.00 | 1.00 | 1.00 | 1.00 | 1902 | 6.65 | ✓ | ✓ | ✓ | 9.19 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-2 | Is there a difference between using big and small letters in strings? | 0.00 | 1.00 | 1.00 | 0.50 | 1514 | 6.64 | ✓ | ✓ | ✓ | 8.25 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-3 | What fraction of the original search space is still considered after second guess in bisection search? | 1.00 | 1.00 | 1.00 | 1.00 | 1869 | 5.50 | ✓ | ✓ | ✓ | 7.54 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-1 | What can we use to hide implementation details of a piece of code? | 1.00 | 1.00 | 1.00 | 1.00 | 1354 | 4.56 | ✓ | ✓ | ✓ | 6.42 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-2 | What can a function have? | 1.00 | 1.00 | 1.00 | 1.00 | 1626 | 4.40 | ✓ | ✓ | ✓ | 6.53 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-3 | What happens to code after return statement in function? | 1.00 | 1.00 | 1.00 | 1.00 | 1561 | 5.76 | ✓ | ✓ | ✓ | 7.44 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:multi-1 | What two ideas are explained in the slides using projector example? | 0.50 | 1.00 | 1.00 | 1.00 | 1411 | 4.29 | ✓ | ✓ | ✓ | 7.09 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-1 | Does sorted(x) mutate x? | 0.00 | 1.00 | 1.00 | 0.50 | 1180 | 3.70 | ✓ | ✓ | ✓ | 5.63 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-2 | Is mutating a list inside a for loop that iterates over it always a good idea? | 1.00 | 1.00 | 1.00 | 1.00 | 1418 | 6.08 | ✓ | ✓ | ✓ | 11.39 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-3 | Is it possible to iterate over tuples? | 1.00 | 1.00 | 1.00 | 1.00 | 1280 | 4.77 | ✓ | ✓ | ✓ | 6.15 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-1 | What error is raised when we use not existing key in dictionary lookup? | 1.00 | 1.00 | 1.00 | 1.00 | 1542 | 4.69 | ✓ | ✓ | ✓ | 304 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-2 | What does recursion do to the problem? | 0.00 | 1.00 | 1.00 | 0.50 | 1309 | 14.46 | ✓ | ✓ | ✓ | 11.32 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-3 | Is recursion always faster then iteration? | 1.00 | 1.00 | 1.00 | 1.00 | 1071 | 5.70 | ✓ | ✓ | ✓ | 36.86 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-4 | What is the formula for a sum of numbers from 0 to n? | 0.00 | 1.00 | 1.00 | 0.50 | 1407 | 9.02 | ✓ | ✓ | ✓ | 8.20 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:multi-1 | In the example of recursive multiplication that is used for explaining the relevance of induction in coding the addition step guarantees correctness for size b. What plays that role in recursive factorial? | 0.50 | 0.50 | 0.50 | 1.00 | 1694 | 6.01 | ✓ | ✓ | ✓ | 10.09 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-1 | How to catch different exceptions separately? | 1.00 | 1.00 | 1.00 | 1.00 | 1458 | 5.62 | ✓ | ✓ | ✓ | 9.81 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-2 | What error is raised when assumptions are not met in assert statement? | 1.00 | 1.00 | 1.00 | 1.00 | 1278 | 5.63 | ✓ | ✓ | ✓ | 6.85 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-3 | How tests are designed when using glass box approach? | 0.00 | 1.00 | 1.00 | 0.50 | 1622 | 4.64 | ✓ | ✗ | ✓ | 6.62 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:multi-1 | What should my function do when the user passes bad input, and why not just return an error value? | 0.50 | 0.50 | 0.50 | 1.00 | 1460 | 5.48 | ✓ | ✓ | ✓ | 8.42 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-1 | What are the two ways of using a class method with parameter "self"? | 0.00 | 1.00 | 1.00 | 0.50 | 1673 | 5.48 | ✓ | ✓ | ✓ | 8.12 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-2 | What will happen to an object when it is no longer accesible? | 1.00 | 1.00 | 1.00 | 1.00 | 1556 | 4.97 | ✓ | ✓ | ✓ | 6.98 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-3 | What attributes did fractions class example have? | 0.00 | 1.00 | 1.00 | 0.50 | 1513 | 5.25 | ✓ | ✓ | ✓ | 7.74 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:multi-1 | What are the two parts of an object's data abstraction, and what are they for a Python list? | 0.50 | 0.50 | 0.50 | 1.00 | 1582 | 5.40 | ✓ | ✓ | ✓ | 8.72 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-1 | What happens if you try to create an attribute for a class instance outside of class definition? | 1.00 | 1.00 | 1.00 | 1.00 | 1833 | 5.45 | ✓ | ✓ | ✓ | 9.10 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-2 | What does a class that inherits get? | 1.00 | 1.00 | 1.00 | 1.00 | 1563 | 4.52 | ✓ | ✓ | ✓ | 6.36 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-3 | What notation is used to get class attributes? | 1.00 | 1.00 | 1.00 | 1.00 | 1579 | 4.18 | ✓ | ✓ | ✗ | 7.87 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:multi-1 | Values of what kind of attributes change and of what kind do not change between two instances of the same class? | 0.50 | 0.50 | 0.50 | 1.00 | 1631 | 5.40 | ✓ | ✓ | ✓ | 8.45 |
| out_of_scope-1 | Who is the president of Peru? | – | – | – | – | 1798 | 4.75 | ✓ | – | – | 7.08 |
| out_of_scope-2 | What is the difference between == and === in JavaScript? | – | – | – | – | 1087 | 5.34 | ✓ | – | – | 7.41 |
| out_of_scope-3 | What is a nullptr? | – | – | – | – | 1436 | 5.17 | ✓ | – | – | 6.47 |
| out_of_scope-4 | What is pydantic library for? | – | – | – | – | 2078 | 8.71 | ✓ | – | – | 42.44 |
| out_of_scope-5 | Who invented steam engine? | – | – | – | – | 2217 | 5.36 | ✓ | – | – | 30.16 |
| out_of_scope-6 | What is the pivot for in quicksort? | – | – | – | – | 1394 | 7.39 | ✓ | – | – | 6.56 |
| out_of_scope-7 | What does git cherry-pick do? | – | – | – | – | 2068 | 5.39 | ✓ | – | – | 7.11 |
| out_of_scope-8 | What does HTTP status code 429 mean? | – | – | – | – | 1588 | 4.70 | ✓ | – | – | 6.02 |
| out_of_scope-9 | Which command displays the current Kubernetes pods? | – | – | – | – | 1869 | 4.25 | ✓ | – | – | 5.55 |
| out_of_scope-10 | How do you undo the last Git commit while keeping the changes staged? | – | – | – | – | 1787 | 5.75 | ✗ | – | – | 8.47 |
