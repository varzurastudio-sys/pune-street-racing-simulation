#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "PSDHUD.generated.h"
UCLASS()
class APSDHUD : public AHUD
{
	GENERATED_BODY()
public:
	virtual void DrawHUD() override;
private:
	void Label(const FString& S, float X, float Y, float Scale, FLinearColor C = FLinearColor(.96f, .95f, .93f), bool bCentre = false); void Minimap(class APSDGameMode* G, class APSDVehiclePawn* Car);
};
