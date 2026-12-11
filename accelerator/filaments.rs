//! Midpoint Neumann integral, SI units. JS supplies at most two sets of
//! 8192 filaments per call. No allocator or imported functions are needed.
const CAPACITY: usize = 16384;
type Segment = [f64; 6];
static mut DATA: [Segment; CAPACITY] = [[0.0; 6]; CAPACITY];

#[no_mangle]
pub extern "C" fn buffer() -> *mut Segment {
    core::ptr::addr_of_mut!(DATA).cast()
}

#[no_mangle]
pub extern "C" fn integral(n: usize, m: usize, softening: f64) -> f64 {
    if n > CAPACITY || m > CAPACITY - n {
        return f64::NAN;
    }
    // This module runs single-threaded and the loop has no imports or callbacks.
    // Each invocation borrows a bounded prefix of the aligned static buffer.
    let data = unsafe { core::slice::from_raw_parts(buffer(), n + m) };
    let mut sum = 0.0;
    for (i, a) in data[..n].iter().enumerate() {
        let mut part = 0.0;
        let others = if m == 0 { &data[i+1..n] } else { &data[n..] };
        for b in others {
            let dot = a[3]*b[3] + a[4]*b[4] + a[5]*b[5];
            if dot == 0.0 { continue; }
            let x = a[0]-b[0];
            let y = a[1]-b[1];
            let z = a[2]-b[2];
            part += dot / (x*x + y*y + z*z + softening).sqrt();
        }
        sum += part;
    }
    sum
}
