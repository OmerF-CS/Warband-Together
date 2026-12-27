package main

import (
	"os"
	"path/filepath"
	"strings"
)

// wseBuild is one version of WSE2 with the changes the co-op campaign needs in its three programs.
type wseBuild struct {
	name                   string
	client, server, battle string // SHA-256 of the files as WSE2 ships them
	clientSum              string // SHA-256 of the patched client
	clientList             []patch
	serverSets             []patchSet // best first: the crash must stay away even if a later change does not fit
	battleSum              string
	battleList             []patch
	testOnly               bool // nobody has played on it yet: only the test build takes it
}

type patchSet struct {
	sum  string
	list []patch
}

var wse1158 = wseBuild{
	name: "1.1.5.8", client: origSHA, server: serverOrigSHA, battle: battleOrigSHA,
	clientSum: patchedSHA, clientList: patches,
	serverSets: []patchSet{{serverPatchedSHA, serverPatches}, {serverLeaveSHA, serverLeavePatches}, {serverSaveSHA, serverSavePatches}, {serverPaceSHA, serverPacePatches}, {serverCrashSHA, serverCrashPatches}},
	battleSum:  battlePatchedSHA, battleList: battlePatches,
}

// WSE2 1.1.5.9 (26.12.2026). The same changes as for 1.1.5.8, moved to where the same instructions stand in that
// build. Its server has no free room behind the code. What is added stands in the body of mbGame::addPartyTrack,
// which returns at once since footprints are off.
var wse1159 = wseBuild{
	name: "1.1.5.9", testOnly: true,
	client:    "4cb88059839688ceac4f2b36c50825062d9b0ea148569510e5b1cca626b36a49",
	server:    "b4a18c471ab78697ec28f1c614512f63328e4abdd37acc046a504f2656642431",
	battle:    "22474a957ecb05be2c9d636023204f07d62975c10f223b0d84ce47c4e58ac3fc",
	clientSum: "54738163c6663da40fa4d7c5e78c2998b1338716747c4d2b8a65d7555b9f87c2", clientList: client1159,
	serverSets: []patchSet{{"fd3d8f9a76b4791c22eaeca4b819136f7e2e50c110cda721b47ef47fe782bdde", server1159},
		{"a1d5fc7e100a1e0876ce46815977237fac45d881736e99a4337b06518ff7adde", serverLeave1159}},
	battleSum: "b870a3471feff4eee518aa986422e83827181fe6e18691c8e7b2a72f6c237898", battleList: battle1159,
}

var client1159 = []patch{
	{0x258, "951d5600", "001e5600"},
	{0x1340dc, "44883d84cd5a00", "90909090909090"},
	{0x13412e, "04", "06"},
	{0x1bb422, "0f86c9030000", "909090909090"},
	{0x1bb42f, "0f84bc030000", "909090909090"},
	{0x1bb43c, "74", "eb"},
	{0x1bb4b0, "833d", "eb18"},
	{0x1bb5ce, "0f8553010000", "909090909090"},
	{0x1bc664, "8bc8c1f904", "e9375b3a00"},
	{0x5621a0, "000000000000000000000000000000000000", "85c00f88f0a5c5ff8bc8c1f904e9b7a4c5ff"},
	{0x62eb6, "83b97c0a0000000f8c93010000", "e905f34f009090909090909090"},
	{0x5621c0, "0000000000000000000000000000000000000000000000000000000000000000", "4883b9b00a0000000f84880eb0ff83b97c0a0000000f8c7b0eb0ffe9e30cb0ff"},
	{0x1b20d8, "ba71150000", "0f31929090"},
	{0x10907c, "f30f1005b4645800", "e85f9145000f1f00"},
	{0x5621e0, "0000000000000000000000000000000000000000000000000000000000000000", "f30f100550d312008b058aa21700ffc883f802770affc0f30f2ad0f30f59c2c3"},
}

// v60 and v61, as serverPatches: experience can go back to nothing, the map runs faster.
var server1159 = append(append([]patch{}, serverLeave1159...),
	patch{0x8585e, "4533c0eb10", "e99dbdffff"},
	patch{0x81600, "7c243041897b2041897b18e8604700008bb424d000000003b424e800000041bfff00000079048bf7eb0a81fe00010000410f4d", "4181f8dcdf19ff75224969fc280a00004803b9403e0100c7878401000000000000c78798010000010000004533c0e940420000"},
	patch{0x7ff5f, "f30f1005f5ef2d00", "e8dc1600000f1f00"},
	patch{0x81640, "42fcff8bc88bd0c1f90483e20f4c63c1488b8da83d01004a8b04c14869d2f057", "f30f100514d92d008b05baad2e00ffc883f802770affc0f30f2ad0f30f59c2c3"},
)

var serverLeave1159 = []patch{
	{0x815a0, "4c", "c3"},
	{0x81700, "40", "c3"},
	{0x815b0, "41574881eca0000000410f1000488b2d0c4d2e0033ff498d43180f57c94c8d4c2430f30f115c2450f30f11", "515241504883ec20e8c30a00004883c42041585a5984c07405e962410000f30f100501000000c3000080bf"},
	{0x815e0, "442428498d43204d8d43080f29442440488bcd448bf241897b08488944242089", "83791001750d8b570c395148740d39514c74088b570ce9a522ffffe94015ffff"},
	{0x86265, "e8c6f4ffff", "e846b3ffff"},
	{0xc5bbc, "74", "eb"},
	{0x7c2b0, "c8", "c0"},
	{0x7c2f7, "c8", "c0"},
	{0xdd743, "e8f853f9ff", "e8983efaff"},
}

var battle1159 = []patch{
	{0xf86bc, "74", "eb"},
}

var wseBuilds = []*wseBuild{&wse1158, &wse1159}

// installedWSE is the build the game file belongs to, nil if it is missing or another one.
func installedWSE(root string) *wseBuild {
	data, err := os.ReadFile(filepath.Join(root, origExe))
	if err != nil {
		return nil
	}
	sum := sha(data)
	for _, b := range wseBuilds {
		if b.client == sum && (!b.testOnly || testBuild == "1") {
			return b
		}
	}
	return nil
}

// wseOf: as installedWSE. A folder whose game file is unknown keeps what worked there before, 1.1.5.8.
func wseOf(root string) *wseBuild {
	if b := installedWSE(root); b != nil {
		return b
	}
	return &wse1158
}

// roomIdentity is what host and guest must have in common: the package, and the build of WSE2 as well.
// It reads as before with 1.1.5.8.
func roomIdentity(root string) string {
	id := campaignCompatibility(filepath.Join(root, "Modules", modName))
	if b := wseOf(root); id != "" && b != &wse1158 {
		id += wseMark + b.name
	}
	return id
}

const wseMark = "-wse2-"

// otherWSE: the same package, only WSE2 differs. Returns both versions.
func otherWSE(host, mine string) (theirs, own string, other bool) {
	split := func(id string) (string, string) {
		pack, name, found := strings.Cut(id, wseMark)
		if !found {
			name = wse1158.name
		}
		return pack, name
	}
	hp, hn := split(host)
	mp, mn := split(mine)
	return hn, mn, hp != "" && hp == mp && hn != mn
}
