#include "PSDWeather.h"
#include "PSDMapSubsystem.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/GameInstance.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"

APSDWeather::APSDWeather()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); auto Add = [this](USceneComponent* C) { C->SetupAttachment(RootComponent); };
	Add(Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"))); Sun->SetMobility(EComponentMobility::Movable); Sun->SetAtmosphereSunLight(true); Add(Sky = CreateDefaultSubobject<USkyLightComponent>(TEXT("Sky"))); Sky->SetMobility(EComponentMobility::Movable); Sky->bRealTimeCapture = true; Add(Atmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Atmosphere"))); Add(Clouds = CreateDefaultSubobject<UVolumetricCloudComponent>(TEXT("Clouds"))); Add(Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog"))); Fog->SetVolumetricFog(true); Add(Post = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Post"))); Post->bUnbound = true;
	Post->Settings.bOverride_AutoExposureMinBrightness = Post->Settings.bOverride_AutoExposureMaxBrightness = true; Post->Settings.bOverride_BloomIntensity = true; Post->Settings.BloomIntensity = .45f; Post->Settings.bOverride_MotionBlurAmount = true; Post->Settings.MotionBlurAmount = .25f;
}
void APSDWeather::BeginPlay()
{
	Super::BeginPlay(); if (const UPSDMapSubsystem* Map = GetGameInstance()->GetSubsystem<UPSDMapSubsystem>()) for (const auto& L : Map->Lamps) { UPointLightComponent* P = NewObject<UPointLightComponent>(this); P->SetupAttachment(RootComponent); P->RegisterComponent(); P->SetWorldLocation(L.Key + FRotator(0, L.Value, 0).Vector() * 220 + FVector(0, 0, 780)); P->SetIntensityUnits(ELightUnits::Lumens); P->SetIntensity(9000); P->SetLightColor(FLinearColor(1.f, .72f, .42f)); P->SetAttenuationRadius(1800); P->SetCastShadows(false); P->MaxDrawDistance = 18000; P->MaxDistanceFadeRange = 3000; P->SetVisibility(false); Lamps.Add(P); }
	Apply(Preset);
}
void APSDWeather::Apply(EPSDWeather P)
{
	Preset = P; struct FP { float Pitch, Yaw, Lux; FLinearColor Colour; float Fog, Wet, MinEV, MaxEV; }; static const FP T[] = { { -48, 55, 75000, { 1, .95f, .88f }, .008f, 0, 11, 14 }, { -8, 8, 22000, { 1, .66f, .38f }, .015f, 0, 8, 12 }, { -42, 120, .35f, { .55f, .65f, 1 }, .02f, 0, 0, 4 }, { -55, 70, 6000, { .82f, .87f, .92f }, .045f, 1, 8, 12 } }; const FP& S = T[int32(P)];
	Sun->SetWorldRotation(FRotator(S.Pitch, S.Yaw, 0)); Sun->SetIntensity(S.Lux); Sun->SetLightSourceAngle(P == EPSDWeather::Monsoon ? 9.f : P == EPSDWeather::Night ? 2.5f : P == EPSDWeather::GoldenHour ? 1.8f : 1.4f); /* soft shadow edges: degrees across the sun disc */ Sun->SetLightColor(S.Colour); Fog->SetFogDensity(S.Fog); Post->Settings.AutoExposureMinBrightness = S.MinEV; Post->Settings.AutoExposureMaxBrightness = S.MaxEV; for (UPointLightComponent* L : Lamps) L->SetVisibility(P == EPSDWeather::Night);
	if (UMaterialParameterCollection* C = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Materials/MPC_Weather.MPC_Weather"))) { UKismetMaterialLibrary::SetScalarParameterValue(this, C, TEXT("Wetness"), S.Wet); UKismetMaterialLibrary::SetScalarParameterValue(this, C, TEXT("Night"), P == EPSDWeather::Night ? 1.f : 0.f); }
}
