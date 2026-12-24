//go:build !windows

package main

import "fmt"

func runCampaignTickerProcess(pid int) error { return nil }
func campaignTickHelper(pid uint32) error    { return fmt.Errorf("campaign console requires Windows") }
