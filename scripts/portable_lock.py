# [origin ref=run-956e3267 req=REQ-NEW-PROJECTS-005 c4=sdd_skills/conductor]
#   [intent]Non-blocking exclusive lock on an open file that works on Linux, macOS and Windows.[/intent]
#   [inv]lock_nb raises BlockingIOError when another process holds the lock; closing the descriptor releases it.[/inv]
# [/origin]

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt
    import os


def lock_nb(fd: int) -> None:
    if fcntl:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return
    os.lseek(fd, 0, os.SEEK_SET)
    try:
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    except OSError as e:
        raise BlockingIOError(e.errno, "lock is held by another process") from e
