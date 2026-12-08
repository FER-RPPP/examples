FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src

COPY ["Events.sln", "./"]
COPY ["Events.EFModel/Events.EFModel.csproj", "Events.EFModel/"]
COPY ["Events.WebAPI/Events.WebAPI.csproj", "Events.WebAPI/"]
COPY ["Events.Tests/Events.Tests.csproj", "Events.Tests/"]
RUN dotnet restore "Events.sln"

COPY . .

FROM build AS testing
RUN dotnet test "Events.sln" --configuration Release --no-restore

FROM testing AS publish
RUN dotnet publish "Events.WebAPI/Events.WebAPI.csproj" \
    --configuration Release \
    --output /app/publish \
    --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS production
WORKDIR /app
COPY --from=publish /app/publish .
ENV ASPNETCORE_URLS=http://+:8080
EXPOSE 8080
ENTRYPOINT ["dotnet", "Events.WebAPI.dll"]
