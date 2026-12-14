(module
  (import "bs" "reply" (func $reply (param i32 i32)))
  (memory (export "memory") 1)
  (data (i32.const 0) "Brokestar SDK | WebAssembly OK")
  (func (export "command_sdk_wasm")
    (call $reply (i32.const 0) (i32.const 30))))
