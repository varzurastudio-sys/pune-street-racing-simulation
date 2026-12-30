using UnrealBuildTool;
public class PuneStreetDriveTarget : TargetRules
{
	public PuneStreetDriveTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game; DefaultBuildSettings = BuildSettingsVersion.Latest; IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PuneStreetDrive");
	}
}
