"""Sample OS process management documentation for testing."""

SAMPLE_DOCUMENTATION = """
# Process Management in Operating Systems

## Process Creation with fork()

The fork() system call creates a new process by duplicating the calling process. 
The new process is referred to as the child process. The calling process is referred 
to as the parent process.

When fork() is called:
- The child process gets a copy of the parent's memory space
- The child process receives a unique Process ID (PID)
- The parent process receives the child's PID as the return value
- The child process receives 0 as the return value from fork()

## Process States

A process can be in one of several states:
- Running: The process is currently executing on the CPU
- Waiting: The process is waiting for an event or I/O completion
- Zombie: The process has terminated but its entry remains in the process table
- Terminated: The process has completed execution

## The wait() System Call

The wait() system call allows a parent process to wait for its child processes to 
terminate. When a child process terminates, it becomes a zombie until the parent 
calls wait() to collect its exit status.

Key behaviors of wait():
- Blocks until a child process terminates
- Returns the PID of the terminated child
- Stores the child's exit status
- Prevents zombie processes when properly used

## Process Tree Structure

Processes form a hierarchical tree structure:
- The init process (PID 1) is the root of all processes
- Each process (except init) has exactly one parent
- A process can have multiple children
- This tree represents parent-child relationships created by fork()

## Inter-Process Relationships

The fork() and wait() system calls work together to manage process lifecycle:
- fork() creates the parent-child relationship
- wait() synchronizes parent and child termination
- Together they prevent resource leaks and zombie processes
- The process tree tracks all active relationships
"""

# Additional focused examples for testing
FORK_WAIT_EXAMPLE = """
The fork() system call creates a child process that is an exact copy of the parent.
After fork(), both processes continue execution. The parent receives the child's PID,
while the child receives 0. The wait() system call allows the parent to suspend execution
until a child terminates, collecting its exit status and preventing zombie processes.
"""

PROCESS_STATES_EXAMPLE = """
Process states include: running (executing on CPU), waiting (blocked for I/O), 
zombie (terminated but not reaped), and terminated. State transitions occur through
system calls like fork() (creates new running process), wait() (may block parent), 
and exit() (moves process to zombie/terminated).
"""

ZOMBIE_PROCESS_EXAMPLE = """
A zombie process occurs when a child process terminates but its parent has not yet
called wait(). The process remains in the process table with a zombie state, consuming
a PID. To prevent zombies, parents should call wait() or establish a signal handler
for SIGCHLD. The init process automatically reaps orphaned zombie children.
"""