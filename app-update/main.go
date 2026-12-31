package main

import (
	"cascade.local/update/engine"
	"os"
)

func main() {
	if engine.Run(os.Args[1:]) != nil {
		os.Exit(1)
	}
}
