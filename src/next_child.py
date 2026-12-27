"""Own a newly launched helper even if the host exits without cleanup."""
import pywin32_bootstrap
import win32api
import win32con
import win32job


def keep_child_local(process):
    """Return a non-inheritable lifetime handle for this Popen child alone."""
    job = win32job.CreateJobObject(None, '')
    info = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
    info['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, info)
    # Popen retains a process handle, so the PID cannot be recycled here.
    handle = win32api.OpenProcess(win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE,
                                  False, process.pid)
    try:
        win32job.AssignProcessToJobObject(job, handle)
    finally:
        handle.Close()
    return job
