#include "PSDHUD.h"
#include "PSDGameMode.h"
#include "PSDMapSubsystem.h"
#include "PSDVehiclePawn.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"

static FString Time(float T) { return FString::Printf(TEXT("%d:%06.3f"), int32(T) / 60, FMath::Fmod(T, 60.f)); }
void APSDHUD::Label(const FString& S, float X, float Y, float Scale, FLinearColor C, bool bCentre) { UFont* F = GEngine->GetLargeFont(); if (bCentre) { float W, H; GetTextSize(S, W, H, F, Scale); X -= W / 2; } DrawText(S, FLinearColor(0, 0, 0, .7f), X + 2, Y + 2, F, Scale); DrawText(S, C, X, Y, F, Scale); }

void APSDHUD::DrawHUD()
{
	Super::DrawHUD(); APSDGameMode* G = GetWorld()->GetAuthGameMode<APSDGameMode>(); if (!G || G->Entries.IsEmpty()) return; APSDVehiclePawn* Car = G->Entries[0].Car.Get(); if (!Car) return; const float W = Canvas->ClipX, H = Canvas->ClipY, U = H / 1080.f; const FLinearColor Red(.65f, .01f, .02f), Gold(1, .65f, .07f);
	if (G->State == EPSDState::Menu) { DrawRect(FLinearColor(.01f, .01f, .01f, .82f), 0, 0, 640 * U, H); Label(TEXT("Pune Street Drive"), 60 * U, 200 * U, 3.2f * U); const TCHAR* M[] = { TEXT("Free drive"), TEXT("Time trial"), TEXT("Street circuit race") }; for (int32 I = 0; I < 3; ++I) { if (G->MenuItem == I) DrawRect(Red, 50 * U, (340 + I * 80) * U, 500 * U, 64 * U); Label(M[I], 74 * U, (354 + I * 80) * U, 2.f * U); } Label(TEXT("Up / Down, Enter to start, T for weather"), 60 * U, 620 * U, 1.3f * U); return; }
	const float CX = W - 210 * U, CY = H - 190 * U, R = 140 * U; auto Arc = [&](float A, float B, FLinearColor C, float T) { for (int32 I = 0; I < 40; ++I) { const float P = FMath::Lerp(A, B, I / 40.f), Q = FMath::Lerp(A, B, (I + 1) / 40.f); auto Pt = [&](float V) { const float K = 2.55f + 3.35f * V; return FVector2D(CX + FMath::Cos(K) * R, CY + FMath::Sin(K) * R); }; DrawLine(Pt(P).X, Pt(P).Y, Pt(Q).X, Pt(Q).Y, C, T); } };
	Arc(0, 1, FLinearColor(.05f, .05f, .05f, .6f), 14 * U); Arc(6200 / 7000.f, 1, Red, 14 * U); Arc(0, FMath::Clamp(Car->Rpm() / 7000.f, 0.f, 1.f), FLinearColor(.95f, .94f, .92f), 9 * U);
	Label(FString::FromInt(FMath::RoundToInt(Car->SpeedKmh())), CX, CY - 40 * U, 5 * U, FLinearColor::White, true); Label(TEXT("km/h"), CX, CY + 62 * U, 1.4f * U, FLinearColor::White, true); const int32 Gr = Car->Gear(); Label(Gr < 0 ? TEXT("R") : Gr == 0 ? TEXT("N") : FString::FromInt(Gr), CX - 110 * U, CY + 40 * U, 2.6f * U, Gold);
	if (G->Mode != EPSDMode::FreeDrive) { Label(Time(G->LapTime), 40 * U, 30 * U, 3 * U); Label(G->Mode == EPSDMode::Race ? FString::Printf(TEXT("Lap %d of %d"), FMath::Min(G->Lap + 1, G->Laps), G->Laps) : FString::Printf(TEXT("Lap %d"), G->Lap + 1), 40 * U, 98 * U, 1.6f * U); if (G->Best > 0) Label(TEXT("Best ") + Time(G->Best), 40 * U, 130 * U, 1.6f * U); if (G->Mode == EPSDMode::Race) Label(FString::Printf(TEXT("%d / %d"), G->PlayerPosition(), G->Entries.Num()), W - 190 * U, 30 * U, 3.4f * U);
		if (const UPSDMapSubsystem* Map = GetGameInstance()->GetSubsystem<UPSDMapSubsystem>()) { const FVector T = Map->Circuit[G->CheckpointIndex()]; const FVector L = Car->GetActorTransform().InverseTransformPosition(T); const float A = FMath::Atan2(L.Y, L.X), X = W / 2, Y = 60 * U; auto Q = [&](float O, float D) { return FVector2D(X + FMath::Sin(A + O) * D * U, Y - FMath::Cos(A + O) * D * U); }; const FVector2D P0 = Q(0, 30), P1 = Q(2.5f, 26), P2 = Q(-2.5f, 26); DrawLine(P0.X, P0.Y, P1.X, P1.Y, FLinearColor::White, 5 * U); DrawLine(P0.X, P0.Y, P2.X, P2.Y, FLinearColor::White, 5 * U); Label(FString::Printf(TEXT("%d m"), FMath::RoundToInt(FVector::Dist2D(T, Car->GetActorLocation()) / 100)), X, 98 * U, 1.5f * U, FLinearColor::White, true); } }
	if (G->State == EPSDState::Countdown) Label(FString::FromInt(3 - FMath::Min(2, int32(G->Phase))), W / 2, H * .3f, 9 * U, FLinearColor::White, true); if (!G->Message.IsEmpty()) Label(G->Message, W / 2, H * .18f, 2 * U, FLinearColor::White, true); if (G->State == EPSDState::Finished) Label(FString::Printf(TEXT("Finished in position %d. Enter to race again, M for menu"), G->PlayerPosition()), W / 2, H * .4f, 2.4f * U, Gold, true);
	Minimap(G, Car);
}
void APSDHUD::Minimap(APSDGameMode* G, APSDVehiclePawn* Car)
{
	const UPSDMapSubsystem* Map = GetGameInstance()->GetSubsystem<UPSDMapSubsystem>(); if (!Map) return; const float U = Canvas->ClipY / 1080.f, R = 150 * U, X = 190 * U, Y = Canvas->ClipY - 190 * U, K = R / 16000.f; const FVector O = Car->GetActorLocation(); const float A = FMath::DegreesToRadians(-Car->GetActorRotation().Yaw - 90.f); DrawRect(FLinearColor(.03f, .03f, .035f, .75f), X - R, Y - R, R * 2, R * 2);
	auto Pt = [&](const FVector& P) { const FVector2D D((P.X - O.X) * K, (P.Y - O.Y) * K); return FVector2D(X + D.X * FMath::Cos(A) - D.Y * FMath::Sin(A), Y + D.X * FMath::Sin(A) + D.Y * FMath::Cos(A)); }; auto In = [&](const FVector2D& P) { return FMath::Abs(P.X - X) < R && FMath::Abs(P.Y - Y) < R; };
	auto Path = [&](const FVector& P, const FVector& Q, FLinearColor C, float T) { const FVector2D M = Pt(P), N = Pt(Q); if (In(M) && In(N)) DrawLine(M.X, M.Y, N.X, N.Y, C, T); }; for (const FPSDEdge& E : Map->Edges) if (FVector::DistSquared2D(E.P[0], O) < FMath::Square(40000.0)) for (int32 I = 1; I < E.P.Num(); ++I) Path(E.P[I - 1], E.P[I], E.HalfWidth > 340 ? FLinearColor(.85f, .83f, .78f) : FLinearColor(.4f, .4f, .38f), E.HalfWidth > 340 ? 5 * U : 2 * U);
	if (G->Mode != EPSDMode::FreeDrive) for (int32 I = 0, N = Map->Circuit.Num(); I < N; ++I) Path(Map->Circuit[I], Map->Circuit[(I + 1) % N], FLinearColor(1, .65f, .05f), 4 * U); for (int32 I = 1; I < G->Entries.Num(); ++I) if (G->Entries[I].Car.IsValid()) { const FVector2D P = Pt(G->Entries[I].Car->GetActorLocation()); if (In(P)) DrawRect(FLinearColor(1, .3f, .02f), P.X - 5 * U, P.Y - 5 * U, 10 * U, 10 * U); } DrawRect(FLinearColor(.8f, .02f, .03f), X - 7 * U, Y - 10 * U, 14 * U, 20 * U);
}
