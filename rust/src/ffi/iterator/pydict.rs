// SPDX-License-Identifier: MPL-2.0
// Copyright ijl (2026)

use crate::ffi::{BorrowedPyRef, PyDictRef, PyObject};

pub(crate) struct PyDictIterator {
    ob: PyDictRef,
    #[cfg(not(Py_GIL_DISABLED))]
    idx: usize,
    len: usize,
    pos: isize,
    next_key: *mut PyObject,
    next_value: *mut PyObject,
}

impl PyDictIterator {
    #[inline]
    pub fn from_dict(ob: PyDictRef) -> Self {
        let len = ob.len();
        Self {
            ob: ob,
            #[cfg(not(Py_GIL_DISABLED))]
            idx: 0,
            len: len,
            pos: 0,
            next_key: core::ptr::null_mut(),
            next_value: core::ptr::null_mut(),
        }
    }

    pub fn len(&self) -> usize {
        self.len
    }
}

impl Iterator for PyDictIterator {
    type Item = (BorrowedPyRef, BorrowedPyRef);

    #[cfg(not(Py_GIL_DISABLED))]
    #[inline(always)]
    fn next(&mut self) -> Option<Self::Item> {
        if self.idx == self.len() {
            return None;
        }

        unsafe {
            crate::ffi::PyDict_Next(
                self.ob.as_ptr(),
                &raw mut self.pos,
                &raw mut self.next_key,
                &raw mut self.next_value,
            );
        }

        self.idx += 1;
        Some((
            BorrowedPyRef::from_ptr(self.next_key),
            BorrowedPyRef::from_ptr(self.next_value),
        ))
    }

    /// The dict must be locked. Other threads can still change it while the lock is
    /// suspended, so iteration ends when `PyDict_Next` does and `len()` is only a hint.
    #[cfg(Py_GIL_DISABLED)]
    #[inline(always)]
    fn next(&mut self) -> Option<Self::Item> {
        let found = unsafe {
            crate::ffi::PyDict_Next(
                self.ob.as_ptr(),
                &raw mut self.pos,
                &raw mut self.next_key,
                &raw mut self.next_value,
            )
        };
        if found == 0 {
            return None;
        }
        Some((
            BorrowedPyRef::from_ptr(self.next_key),
            BorrowedPyRef::from_ptr(self.next_value),
        ))
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        let len = self.len();
        (len, Some(len))
    }
}

impl ExactSizeIterator for PyDictIterator {
    fn len(&self) -> usize {
        self.len()
    }
}

impl core::iter::FusedIterator for PyDictIterator {}

#[cfg(all(feature = "trusted_len", not(Py_GIL_DISABLED)))]
unsafe impl core::iter::TrustedLen for PyDictIterator {}
