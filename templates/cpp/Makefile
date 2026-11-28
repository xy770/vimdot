BUILD := build
CXX   := $(shell command -v clang++ 2>/dev/null || command -v g++ 2>/dev/null || echo c++)

$(BUILD)/build.ninja:
	cmake -S . -B $(BUILD) -G Ninja -DCMAKE_CXX_COMPILER=$(CXX) -DCMAKE_EXPORT_COMPILE_COMMANDS=ON

compdb: $(BUILD)/build.ninja
	@ln -sf $(BUILD)/compile_commands.json compile_commands.json
	@echo "compile_commands.json -> 项目根"

build: $(BUILD)/build.ninja
	@cmake --build $(BUILD) -j

run: build
	@./$(BUILD)/app

clean:
	rm -rf $(BUILD) compile_commands.json

fmt:
	clang-format -i src/*.cpp include/*.h modules/* 2>/dev/null || true

.PHONY: build run compdb clean fmt
