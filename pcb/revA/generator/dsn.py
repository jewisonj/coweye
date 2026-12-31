import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
if sys.argv[2] == "export":
    print("export", pcbnew.ExportSpecctraDSN(b, sys.argv[3]))
else:
    print("import", pcbnew.ImportSpecctraSES(b, sys.argv[3]))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.SaveBoard(sys.argv[4], b)
    print("tracks", len(b.GetTracks()))
