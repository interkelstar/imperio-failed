# Browser input privacy at the observation boundary

A flat UI Automation query can omit an `Edit` and still return its descendants.
For example, a browser may expose a draft as `Document → Edit → Group → Text`.
The original browser snapshot read the group's name in an inert reproduction.
Checking ancestry at answer time was too late to protect the local passage
index, the planner or the set of action targets.

## What changed

* `Access.snapshot` collects browser edit identities before and after the
  page cache request. It excludes both sets, including descendants, before
  Python reads cached labels or retains element references. Both full and
  navigation snapshots use this check. A disappearing field cannot expose
  a descendant already identified in the first pass.
* The identity queries use only control type, password flag and runtime ID.
  Each pass fetches direct children with the fields. Only composite fields
  need a separate subtree query. Native snapshots retain their existing
  single edit pass and live ancestry check.
* Missing or conflicting field identities, mismatched children, password
  surfaces and failed metadata queries prevent publication. Cancellation
  propagates. The user-facing error omits provider details.

## Evidence and limits

Six synthetic browser tests in `src/test_desk_match.py` cover an offscreen
passage, a scroll container and a button inside a field, together with 26
ordinary passages that must reach the mock encoder. Other checks exercise
fields appearing and disappearing, metadata failures on either side of the
read, child replacement, password flags, role changes and interruption.
The old code failed on a forbidden label read. The updated inert suite
passed 135 tests with the following command from the repository root.

```powershell
& .\.local\py\python.exe -I -B -X utf8 -c "import sys,unittest; sys.path.insert(0,r'bench\revision'); unittest.main(module=None,argv=['unittest','test_desk_match','test_desk_session','test_desk_windows','ancestry','navigation','native_ancestry.NativeAncestry','rebind','focus_loss'])"
```

The UIA provider can populate its transient flat cache with descendant
names. The exclusion applies before Python extracts those names for a scene.
Separate UIA calls are not atomic. An editor created and removed entirely
between metadata reads, an editor exposed under an unrelated role, or a
draft mirrored in an ordinary page label is outside this guarantee.
The inert checks do not measure installed browser behavior or the extra
provider time. Those require a separate isolated desktop trial.
