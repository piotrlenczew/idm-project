# golden_docs_hybrid · qwen3.5:4b · 20261206-190924

## Średnie

| | pytań | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | retrieve_s |
|---|---|---|---|---|---|---|---|
| **wszystkie** | 110 | **0.69** | **0.86** | **0.92** | **0.84** | **1553** | **0.40** |
| easy | 80 | 0.78 | 0.93 | 0.96 | 0.85 | 1533 | 0.41 |
| missing-semester | 50 | 0.78 | 0.91 | 0.96 | 0.92 | 1731 | 0.44 |
| mit-6-0001 | 50 | 0.60 | 0.82 | 0.87 | 0.77 | 1349 | 0.38 |
| multi | 20 | 0.35 | 0.62 | 0.72 | 0.82 | 1568 | 0.43 |
| out_of_scope | 10 | – | – | – | – | 1685 | 0.28 |

## Pytania

| id | pytanie | recall@1 | recall@3 | recall@5 | mrr | ctx_chars | retrieve_s |
|---|---|---|---|---|---|---|---|
| missing-semester/agentic-coding.md:easy-1 | Why do most AI coding tools raise privacy concerns in their standard configuration? | 1.00 | 1.00 | 1.00 | 1.00 | 1525 | 0.50 |
| missing-semester/agentic-coding.md:easy-2 | How do chat apps and agents handle multi-turn conversations with an LLM? | 1.00 | 1.00 | 1.00 | 1.00 | 2240 | 0.28 |
| missing-semester/agentic-coding.md:easy-3 | What is context compaction in coding agents? | 1.00 | 1.00 | 1.00 | 1.00 | 1998 | 0.40 |
| missing-semester/agentic-coding.md:easy-4 | What does the lecture recommend doing about the risk of AI tools making mistakes in code? | 1.00 | 1.00 | 1.00 | 1.00 | 1795 | 0.31 |
| missing-semester/agentic-coding.md:multi-1 | What are coding agents, and which of their capabilities does the lecture suggest practicing on an unfamiliar codebase? | 0.00 | 0.50 | 1.00 | 0.50 | 1618 | 0.41 |
| missing-semester/beyond-code.md:easy-1 | Besides coding at their own keyboard, what else takes up a sizeable chunk of an engineer's time according to the lecture? | 1.00 | 1.00 | 1.00 | 1.00 | 1902 | 1.49 |
| missing-semester/beyond-code.md:easy-2 | Why should you disclose when AI meaningfully contributed to your work? | 1.00 | 1.00 | 1.00 | 1.00 | 1977 | 0.72 |
| missing-semester/beyond-code.md:easy-3 | What four questions should a good README answer, and in what order? | 1.00 | 1.00 | 1.00 | 1.00 | 1398 | 0.43 |
| missing-semester/beyond-code.md:easy-4 | Why does the lecture recommend stating your understanding first when asking a question? | 1.00 | 1.00 | 1.00 | 1.00 | 2040 | 1.40 |
| missing-semester/beyond-code.md:multi-1 | The exercises ask you to practice creating a minimal reproducible example. Why are such examples valuable when reporting a bug? | 0.50 | 1.00 | 1.00 | 1.00 | 1661 | 0.32 |
| missing-semester/code-quality.md:easy-1 | Give an example of a set of strings that cannot be matched by a standard regular expression. | 1.00 | 1.00 | 1.00 | 1.00 | 1514 | 0.45 |
| missing-semester/code-quality.md:easy-2 | What is one major benefit of using a code auto-formatter? | 1.00 | 1.00 | 1.00 | 1.00 | 1745 | 0.26 |
| missing-semester/code-quality.md:easy-3 | What approach to learning regular expressions does the lecture recommend? | 1.00 | 1.00 | 1.00 | 1.00 | 1695 | 0.25 |
| missing-semester/code-quality.md:easy-4 | What problem do command runners like just solve in a project? | 1.00 | 1.00 | 1.00 | 1.00 | 1808 | 0.26 |
| missing-semester/code-quality.md:multi-1 | How can regular expressions be used when running tests, and what kinds of tests does the lecture distinguish by granularity? | 0.00 | 1.00 | 1.00 | 0.50 | 1666 | 0.44 |
| missing-semester/command-line-environment.md:easy-1 | Why are terminal multiplexers like tmux especially convenient when working with remote machines? | 1.00 | 1.00 | 1.00 | 1.00 | 1339 | 0.30 |
| missing-semester/command-line-environment.md:easy-2 | What happens under the hood when you press Ctrl-C while a command is running in the terminal? | 1.00 | 1.00 | 1.00 | 1.00 | 1760 | 0.29 |
| missing-semester/command-line-environment.md:easy-3 | When is it particularly useful to integrate an LLM into a shell pipeline? | 1.00 | 1.00 | 1.00 | 1.00 | 1554 | 0.63 |
| missing-semester/command-line-environment.md:easy-4 | In the SSH exercises, how can you access a web server running on port 8888 in your VM from your local machine? | 1.00 | 1.00 | 1.00 | 1.00 | 1573 | 0.50 |
| missing-semester/command-line-environment.md:easy-5 | What does the special `--` argument do in a command like `cmd --flag -- --notaflag`? | 1.00 | 1.00 | 1.00 | 1.00 | 1565 | 0.45 |
| missing-semester/command-line-environment.md:multi-1 | How does shell scripting differ from most programming languages, and how do the lecture's exercises suggest making your shell environment customized and reproducible across machines? | 0.50 | 0.50 | 0.50 | 1.00 | 1449 | 0.44 |
| missing-semester/command-line-environment.md:multi-2 | How does a command-line program report errors, both in its output streams and in its exit status, and how can the shell react to them? | 0.50 | 0.50 | 0.50 | 1.00 | 1772 | 0.50 |
| missing-semester/course-shell.md:easy-1 | How is the Missing Semester class structured? | 0.00 | 1.00 | 1.00 | 0.33 | 1487 | 0.25 |
| missing-semester/course-shell.md:easy-2 | What problem is the Missing Semester class trying to address? | 1.00 | 1.00 | 1.00 | 1.00 | 1642 | 0.45 |
| missing-semester/course-shell.md:easy-3 | Why does `cd` have to be built into the shell rather than be a standalone program? | 0.00 | 1.00 | 1.00 | 0.50 | 1913 | 0.47 |
| missing-semester/course-shell.md:easy-4 | What will the lecture following the shell introduction cover? | 0.00 | 0.00 | 1.00 | 0.25 | 1089 | 0.27 |
| missing-semester/course-shell.md:easy-5 | What is the difference between absolute and relative paths in the shell? | 1.00 | 1.00 | 1.00 | 1.00 | 2130 | 0.26 |
| missing-semester/course-shell.md:multi-1 | Why does the course focus on bash rather than other shells, and what does `set -euo pipefail` do in a bash script? | 0.50 | 1.00 | 1.00 | 1.00 | 1858 | 0.52 |
| missing-semester/debugging-profiling.md:easy-1 | How can you find out which process is using a given network port, e.g., 8080? | 1.00 | 1.00 | 1.00 | 1.00 | 1577 | 0.33 |
| missing-semester/debugging-profiling.md:easy-2 | Why should you use profilers instead of optimizing code up front? | 1.00 | 1.00 | 1.00 | 1.00 | 1653 | 0.26 |
| missing-semester/debugging-profiling.md:easy-3 | What limitations should you keep in mind when using LLMs for debugging? | 1.00 | 1.00 | 1.00 | 1.00 | 1612 | 0.41 |
| missing-semester/debugging-profiling.md:easy-4 | What does Valgrind's massif tool help you find? | 1.00 | 1.00 | 1.00 | 1.00 | 1606 | 0.30 |
| missing-semester/debugging-profiling.md:easy-5 | What kinds of memory errors does AddressSanitizer (ASan) detect? | 1.00 | 1.00 | 1.00 | 1.00 | 2161 | 0.26 |
| missing-semester/debugging-profiling.md:multi-1 | How should you format debug print/log output so it is useful later, and what does the merge sort exercise suggest using instead of prints to find the bug? | 0.50 | 0.50 | 1.00 | 1.00 | 1991 | 0.50 |
| missing-semester/development-environment.md:easy-1 | How do you enter and leave Insert mode in Vim? | 1.00 | 1.00 | 1.00 | 1.00 | 1707 | 0.34 |
| missing-semester/development-environment.md:easy-2 | How does inline chat differ from AI autocomplete? | 1.00 | 1.00 | 1.00 | 1.00 | 2138 | 0.26 |
| missing-semester/development-environment.md:easy-3 | How do you undo and redo changes in Vim? | 1.00 | 1.00 | 1.00 | 1.00 | 1252 | 0.34 |
| missing-semester/development-environment.md:easy-4 | Which AI IDEs does the lecture recommend, and who can use GitHub Copilot for free? | 1.00 | 1.00 | 1.00 | 1.00 | 1864 | 1.43 |
| missing-semester/development-environment.md:multi-1 | What is a key limitation of AI autocomplete, and how does the fizz buzz example use Vim to fix code that is not at the cursor, e.g., the missing call to `main`? | 0.50 | 0.50 | 0.50 | 1.00 | 2184 | 0.43 |
| missing-semester/shipping-code.md:easy-1 | What does the Python version specifier `~=2.1.0` mean? | 1.00 | 1.00 | 1.00 | 1.00 | 1601 | 0.35 |
| missing-semester/shipping-code.md:easy-2 | What is "dependency hell", and how can virtual environments help with it? | 0.00 | 1.00 | 1.00 | 0.50 | 1845 | 0.31 |
| missing-semester/shipping-code.md:easy-3 | What does "shipping code" mean according to the lecture? | 1.00 | 1.00 | 1.00 | 1.00 | 1522 | 0.28 |
| missing-semester/shipping-code.md:easy-4 | What is the main difference between virtual machines and containers? | 1.00 | 1.00 | 1.00 | 1.00 | 1911 | 0.31 |
| missing-semester/shipping-code.md:easy-5 | What is a Python wheel and what does it contain? | 0.00 | 1.00 | 1.00 | 0.50 | 1684 | 0.39 |
| missing-semester/shipping-code.md:multi-1 | One exercise asks you to create and inspect a lockfile. What is a lock file, and why are exact pins appropriate for applications but not for libraries? | 0.50 | 0.50 | 1.00 | 1.00 | 1976 | 0.38 |
| missing-semester/version-control.md:easy-1 | What is the difference between `git fetch` and `git pull`? | 1.00 | 1.00 | 1.00 | 1.00 | 1835 | 0.32 |
| missing-semester/version-control.md:easy-2 | What types of objects does Git store, and how are they addressed? | 1.00 | 1.00 | 1.00 | 1.00 | 1768 | 0.42 |
| missing-semester/version-control.md:easy-3 | How do version control systems track changes to a folder? | 1.00 | 1.00 | 1.00 | 1.00 | 1182 | 0.25 |
| missing-semester/version-control.md:easy-4 | Which resource does the lecture highly recommend for learning to use Git proficiently, and which chapters should you read? | 1.00 | 1.00 | 1.00 | 1.00 | 1990 | 0.36 |
| missing-semester/version-control.md:multi-1 | In the merge conflict exercise you create branches `salty` and `sweet`. What is a branch name like `master` in Git's data model, and how does it differ from a commit object? | 0.50 | 0.50 | 0.50 | 1.00 | 1781 | 0.59 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-1 | What is the collaboration policy for problem sets in MIT 6.0001? | 0.00 | 0.00 | 1.00 | 0.25 | 1024 | 0.34 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-2 | What can happen when a program has no semantic errors but means something different than the programmer intended? | 1.00 | 1.00 | 1.00 | 1.00 | 1271 | 0.36 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-3 | What is the difference between scalar and non-scalar objects? | 1.00 | 1.00 | 1.00 | 1.00 | 1156 | 0.30 |
| mit-6-0001/MIT6_0001F16_Lec1.pdf:multi-1 | Which topics does MIT 6.0001 Lecture 1 cover, and what is an example of a static semantic error in a programming language? | 0.50 | 0.50 | 0.50 | 1.00 | 1176 | 0.45 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-1 | What complexity classes do loops and nested loops typically give rise to? | 1.00 | 1.00 | 1.00 | 1.00 | 1169 | 0.40 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-2 | What happens to lower-order terms when adding complexities? | 1.00 | 1.00 | 1.00 | 1.00 | 1418 | 0.25 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-3 | What complexity does finding out if a list is a subset of another list have? | 0.00 | 0.00 | 0.00 | 0.00 | 1209 | 0.30 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-4 | What are the problems when trying to understand the efficiency of a program? | 1.00 | 1.00 | 1.00 | 1.00 | 1850 | 0.27 |
| mit-6-0001/MIT6_0001F16_Lec10.pdf:multi-1 | Provide me the complexities that are lower than the complexity of finding an intersection of two lists. | 0.00 | 0.00 | 0.00 | 0.00 | 1069 | 0.43 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-1 | What game was given as example of exponential complexity? | 1.00 | 1.00 | 1.00 | 1.00 | 1346 | 0.30 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-2 | Give me the complexity classes in order from lowest to highest. | 1.00 | 1.00 | 1.00 | 1.00 | 1038 | 0.27 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-3 | What is the third step of bisection algorithm? | 0.00 | 1.00 | 1.00 | 0.50 | 1403 | 0.39 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-4 | When can a loop be of constant complexity? | 0.00 | 1.00 | 1.00 | 0.33 | 1105 | 0.25 |
| mit-6-0001/MIT6_0001F16_Lec11.pdf:multi-1 | The lecture says that quadratic complexity often arises from recursive function calls. Does recursive Fibonacci have that complexity? | 0.50 | 0.50 | 1.00 | 1.00 | 891 | 0.32 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-1 | How does monkey sort attempt to sort a collection of elements? | 1.00 | 1.00 | 1.00 | 1.00 | 1099 | 0.33 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-2 | When is using binary search is a better approach than linear search? | 1.00 | 1.00 | 1.00 | 1.00 | 1386 | 0.33 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-3 | What is the stop condition of bubble sort? | 1.00 | 1.00 | 1.00 | 1.00 | 1217 | 0.25 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-4 | What are the three A's of computational thinking? | 0.00 | 1.00 | 1.00 | 0.33 | 1434 | 0.25 |
| mit-6-0001/MIT6_0001F16_Lec12.pdf:multi-1 | What approach to solving a problem is shared by both bisection search and merge sort? | 0.50 | 1.00 | 1.00 | 1.00 | 1434 | 0.56 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-1 | When does Python execute the expressions inside an if block? | 1.00 | 1.00 | 1.00 | 1.00 | 1494 | 1.37 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-2 | Is it always possible to use while loop instead of for loop? | 1.00 | 1.00 | 1.00 | 1.00 | 1349 | 0.28 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-3 | What happens with the value in for loop every iteration? | 1.00 | 1.00 | 1.00 | 1.00 | 1333 | 0.43 |
| mit-6-0001/MIT6_0001F16_Lec2.pdf:multi-1 | How does Python know which statements belong to a block of code, and what is the body of the for loop that prints numbers from 0 to 4 in the lecture's example? | 0.00 | 1.00 | 1.00 | 0.50 | 1303 | 0.42 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-1 | How to create a reverse of a string using slicing? | 0.00 | 0.00 | 1.00 | 0.25 | 1661 | 0.26 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-2 | Is there a difference between using big and small letters in strings? | 0.00 | 1.00 | 1.00 | 0.33 | 1341 | 0.43 |
| mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-3 | What fraction of the original search space is still considered after second guess in bisection search? | 1.00 | 1.00 | 1.00 | 1.00 | 1444 | 0.32 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-1 | What can we use to hide implementation details of a piece of code? | 1.00 | 1.00 | 1.00 | 1.00 | 2003 | 0.28 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-2 | What can a function have? | 0.00 | 1.00 | 1.00 | 0.33 | 1579 | 0.22 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-3 | What happens to code after return statement in function? | 1.00 | 1.00 | 1.00 | 1.00 | 1010 | 0.40 |
| mit-6-0001/MIT6_0001F16_Lec4.pdf:multi-1 | What two ideas are explained in the slides using projector example? | 0.50 | 1.00 | 1.00 | 1.00 | 887 | 0.26 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-1 | Does sorted(x) mutate x? | 0.00 | 1.00 | 1.00 | 0.50 | 752 | 0.24 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-2 | Is mutating a list inside a for loop that iterates over it always a good idea? | 1.00 | 1.00 | 1.00 | 1.00 | 1377 | 0.44 |
| mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-3 | Is it possible to iterate over tuples? | 1.00 | 1.00 | 1.00 | 1.00 | 822 | 0.47 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-1 | What error is raised when we use not existing key in dictionary lookup? | 1.00 | 1.00 | 1.00 | 1.00 | 1175 | 1.74 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-2 | What does recursion do to the problem? | 1.00 | 1.00 | 1.00 | 1.00 | 1178 | 0.24 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-3 | Is recursion always faster then iteration? | 1.00 | 1.00 | 1.00 | 1.00 | 885 | 0.27 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-4 | What is the formula for a sum of numbers from 0 to n? | 1.00 | 1.00 | 1.00 | 1.00 | 1260 | 0.30 |
| mit-6-0001/MIT6_0001F16_Lec6.pdf:multi-1 | In the example of recursive multiplication that is used for explaining the relevance of induction in coding the addition step guarantees correctness for size b. What plays that role in recursive factorial? | 0.50 | 0.50 | 0.50 | 1.00 | 1832 | 0.55 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-1 | How to catch different exceptions separately? | 0.00 | 0.00 | 0.00 | 0.00 | 1585 | 0.24 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-2 | What error is raised when assumptions are not met in assert statement? | 1.00 | 1.00 | 1.00 | 1.00 | 1246 | 0.26 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-3 | How tests are designed when using glass box approach? | 0.00 | 1.00 | 1.00 | 0.50 | 1920 | 0.40 |
| mit-6-0001/MIT6_0001F16_Lec7.pdf:multi-1 | What should my function do when the user passes bad input, and why not just return an error value? | 0.00 | 0.50 | 0.50 | 0.50 | 1360 | 0.32 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-1 | What are the two ways of using a class method with parameter "self"? | 0.00 | 0.00 | 0.00 | 0.00 | 1419 | 0.28 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-2 | What will happen to an object when it is no longer accesible? | 1.00 | 1.00 | 1.00 | 1.00 | 1917 | 0.43 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-3 | What attributes did fractions class example have? | 0.00 | 1.00 | 1.00 | 0.50 | 1511 | 0.25 |
| mit-6-0001/MIT6_0001F16_Lec8.pdf:multi-1 | What are the two parts of an object's data abstraction, and what are they for a Python list? | 0.50 | 0.50 | 0.50 | 1.00 | 1553 | 0.32 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-1 | What happens if you try to create an attribute for a class instance outside of class definition? | 1.00 | 1.00 | 1.00 | 1.00 | 1404 | 0.38 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-2 | What does a class that inherits get? | 1.00 | 1.00 | 1.00 | 1.00 | 1606 | 0.34 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-3 | What notation is used to get class attributes? | 1.00 | 1.00 | 1.00 | 1.00 | 1634 | 0.24 |
| mit-6-0001/MIT6_0001F16_Lec9.pdf:multi-1 | Values of what kind of attributes change and of what kind do not change between two instances of the same class? | 0.00 | 0.50 | 0.50 | 0.50 | 1895 | 0.35 |
| out_of_scope-1 | Who is the president of Peru? | – | – | – | – | 1814 | 0.38 |
| out_of_scope-2 | What is the difference between == and === in JavaScript? | – | – | – | – | 1476 | 0.25 |
| out_of_scope-3 | What is a nullptr? | – | – | – | – | 1386 | 0.23 |
| out_of_scope-4 | What is pydantic library for? | – | – | – | – | 1649 | 0.24 |
| out_of_scope-5 | Who invented steam engine? | – | – | – | – | 1824 | 0.32 |
| out_of_scope-6 | What is the pivot for in quicksort? | – | – | – | – | 1468 | 0.24 |
| out_of_scope-7 | What does git cherry-pick do? | – | – | – | – | 2096 | 0.25 |
| out_of_scope-8 | What does HTTP status code 429 mean? | – | – | – | – | 1723 | 0.26 |
| out_of_scope-9 | Which command displays the current Kubernetes pods? | – | – | – | – | 1742 | 0.37 |
| out_of_scope-10 | How do you undo the last Git commit while keeping the changes staged? | – | – | – | – | 1668 | 0.28 |
