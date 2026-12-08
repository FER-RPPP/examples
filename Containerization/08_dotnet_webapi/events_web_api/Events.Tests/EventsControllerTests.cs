using Events.EFModel;
using Events.EFModel.Entities;
using Events.WebAPI.Controllers;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging.Abstractions;

namespace Events.Tests;

public class EventsControllerTests : IDisposable
{
    private readonly EventsDbContext _dbContext;
    private readonly EventsController _controller;

    public EventsControllerTests()
    {
        var options = new DbContextOptionsBuilder<EventsDbContext>()
            .UseInMemoryDatabase(Guid.NewGuid().ToString())
            .Options;

        _dbContext = new EventsDbContext(options);
        _dbContext.Event.AddRange(
            new Event { Id = 1, Name = "Later Event", EventDate = new DateOnly(2026, 6, 3) },
            new Event { Id = 2, Name = "Earlier Event", EventDate = new DateOnly(2026, 3, 12) });
        _dbContext.SaveChanges();

        _controller = new EventsController(_dbContext, NullLogger<EventsController>.Instance);
    }

    [Fact]
    public async Task GetEvents_ReturnsEventsInDateOrder()
    {
        var result = await _controller.GetEvents(CancellationToken.None);

        var events = Assert.IsAssignableFrom<IReadOnlyList<Event>>(result.Value);
        Assert.Equal(new[] { 2, 1 }, events.Select(item => item.Id));
    }

    [Fact]
    public async Task GetEvent_ReturnsMatchingEvent()
    {
        var result = await _controller.GetEvent(1, CancellationToken.None);

        var eventItem = Assert.IsType<Event>(result.Value);
        Assert.Equal("Later Event", eventItem.Name);
    }

    [Fact]
    public async Task GetEvent_ReturnsNotFoundForUnknownId()
    {
        var result = await _controller.GetEvent(99, CancellationToken.None);

        Assert.IsType<NotFoundResult>(result.Result);
    }

    public void Dispose() => _dbContext.Dispose();
}
