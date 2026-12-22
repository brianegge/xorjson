// SPDX-License-Identifier: MPL-2.0

/// Holds a Python object's per-object lock on free-threaded builds, as
/// `Py_BEGIN_CRITICAL_SECTION` does. Use it through `lock_object!`, which keeps the
/// section at a fixed stack address: CPython links it into the thread state by address.
///
/// CPython suspends the section while the thread blocks, for example on a nested lock or
/// in Python code called from a callback. Other threads can then change the container,
/// so code under the lock rereads its size at each step and holds a reference to any
/// item whose serialization can block.
pub(crate) struct CriticalSection {
    section: core::mem::MaybeUninit<pyo3_ffi::PyCriticalSection>,
}

pub(crate) struct CriticalSectionGuard<'a> {
    section: &'a mut CriticalSection,
}

impl CriticalSection {
    #[inline(always)]
    pub const fn new() -> Self {
        Self {
            section: core::mem::MaybeUninit::uninit(),
        }
    }

    #[inline(always)]
    pub fn begin(&mut self, op: *mut pyo3_ffi::PyObject) -> CriticalSectionGuard<'_> {
        unsafe {
            pyo3_ffi::PyCriticalSection_Begin(self.section.as_mut_ptr(), op);
        }
        CriticalSectionGuard { section: self }
    }
}

impl Drop for CriticalSectionGuard<'_> {
    #[inline(always)]
    fn drop(&mut self) {
        unsafe {
            pyo3_ffi::PyCriticalSection_End(self.section.section.as_mut_ptr());
        }
    }
}
