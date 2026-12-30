using UnrealBuildTool;
public class PuneStreetDriveEditorTarget : TargetRules
{
	public PuneStreetDriveEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor; DefaultBuildSettings = BuildSettingsVersion.Latest; IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PuneStreetDrive");
	}
}
