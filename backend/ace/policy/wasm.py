"""A small host for policies that OPA has compiled to Wasm.

It follows OPA's documented Wasm interface (ABI 1.x).
"""

import json
import tarfile
import threading
from pathlib import Path
from typing import Any

import wasmtime

# Instructions allowed for one decision. A normal one uses a small fraction.
FUEL = 50_000_000


class PolicyError(Exception):
    """The policies could not be loaded, or could not reach a decision."""


class PolicyBundle:
    """Evaluates the decisions in a bundle, one at a time."""

    def __init__(self, path: Path, required: list[str], fuel: int = FUEL) -> None:
        try:
            with tarfile.open(path) as bundle:
                files = {
                    name: _member(bundle, name)
                    for name in (".manifest", "data.json", "policy.wasm")
                }
            self.revision: str = json.loads(files[".manifest"])["revision"]
            self._data = files["data.json"]
            config = wasmtime.Config()
            config.consume_fuel = True
            self._engine = wasmtime.Engine(config)
            self._module = wasmtime.Module(self._engine, files["policy.wasm"])
        except (OSError, ValueError, KeyError, tarfile.TarError, wasmtime.WasmtimeError) as error:
            raise PolicyError("The policy bundle could not be read.") from error
        self._fuel = fuel
        self._lock = threading.Lock()
        self._start()
        missing = set(required) - set(self._entrypoints)
        if missing:
            raise PolicyError(f"The policy bundle has no decision for {min(missing)}.")

    def decide(self, entrypoint: str, request: Any, fuel: int | None = None) -> Any:
        """The policy's result, or PolicyError if it has none.

        ``fuel`` replaces the usual limit for this one decision.
        """
        with self._lock:
            try:
                self._store.set_fuel(fuel or self._fuel)
                results = self._evaluate(self._entrypoints[entrypoint], request)
            except (wasmtime.WasmtimeError, wasmtime.Trap, KeyError, ValueError) as error:
                # Memory may be half-written after a failure, so begin again.
                self._start()
                raise PolicyError("A policy could not reach a decision.") from error
        if len(results) != 1:
            raise PolicyError("A policy gave no decision.")
        return results[0]["result"]

    def _start(self) -> None:
        """Create a fresh instance and load the policies' data into it."""
        try:
            self._store = wasmtime.Store(self._engine)
            self._store.set_fuel(self._fuel)
            self._memory = wasmtime.Memory(
                self._store, wasmtime.MemoryType(wasmtime.Limits(5, None))
            )
            linker = wasmtime.Linker(self._engine)
            linker.define(self._store, "env", "memory", self._memory)
            i32 = wasmtime.ValType.i32()
            linker.define_func("env", "opa_abort", wasmtime.FuncType([i32], []), self._abort)
            linker.define_func(
                "env", "opa_println", wasmtime.FuncType([i32], []), lambda address: None
            )
            for count in range(5):
                kind = wasmtime.FuncType([i32] * (count + 2), [i32])
                linker.define_func("env", f"opa_builtin{count}", kind, self._builtin)
            self._exports = linker.instantiate(self._store, self._module).exports(self._store)
            builtins = self._load(self._call("builtins"))
            if builtins:
                raise PolicyError(f"The policies use {min(builtins)}, which Wasm does not support.")
            self._entrypoints: dict[str, int] = self._load(self._call("entrypoints"))
            self._data_address = self._parse(self._data)
            self._heap = self._call("opa_heap_ptr_get")
        except (wasmtime.WasmtimeError, wasmtime.Trap, KeyError) as error:
            raise PolicyError("The policy bundle could not be started.") from error

    def _evaluate(self, entrypoint: int, request: Any) -> Any:
        self._call("opa_heap_ptr_set", self._heap)
        text = json.dumps(request).encode()
        address = self._write(text)
        heap = self._call("opa_heap_ptr_get")
        json_format = 0
        result = self._call(
            "opa_eval", 0, entrypoint, self._data_address, address, len(text), heap, json_format
        )
        return json.loads(self._text(result))

    def _call(self, name: str, *arguments: int) -> int:
        return self._exports[name](self._store, *arguments)

    def _write(self, data: bytes) -> int:
        address = self._call("opa_malloc", len(data))
        self._memory.write(self._store, data, address)
        return address

    def _parse(self, data: bytes) -> int:
        address = self._call("opa_json_parse", self._write(data), len(data))
        if not address:
            raise PolicyError("The policies' data could not be read.")
        return address

    def _load(self, address: int) -> Any:
        return json.loads(self._text(self._call("opa_json_dump", address)))

    def _text(self, address: int) -> str:
        """Read a string that ends with a zero byte."""
        found = bytearray()
        size = self._memory.data_len(self._store)
        while address < size:
            chunk = self._memory.read(self._store, address, min(address + 4096, size))
            text, end, _ = bytes(chunk).partition(b"\0")
            found += text
            if end:
                break
            address += len(chunk)
        return found.decode()

    def _abort(self, address: int) -> None:
        raise wasmtime.WasmtimeError(f"The policy stopped: {self._text(address)}")

    def _builtin(self, *arguments: int) -> int:
        raise wasmtime.WasmtimeError("The policy called a function Wasm does not support.")


def _member(bundle: tarfile.TarFile, name: str) -> bytes:
    for member in bundle:
        if member.name.lstrip("/") == name:
            file = bundle.extractfile(member)
            if file:
                return file.read()
    raise KeyError(name)
