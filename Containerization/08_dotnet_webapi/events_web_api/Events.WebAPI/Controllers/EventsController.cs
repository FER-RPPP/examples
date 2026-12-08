using Events.EFModel;
using Events.EFModel.Entities;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace Events.WebAPI.Controllers;

[ApiController]
[Route("api/[controller]")]
public class EventsController(EventsDbContext dbContext, ILogger<EventsController> logger) : ControllerBase
{
    [HttpGet]
    public async Task<ActionResult<IReadOnlyList<Event>>> GetEvents(CancellationToken cancellationToken)
    {
        var events = await dbContext.Event
            .AsNoTracking()
            .OrderBy(item => item.EventDate)
            .ThenBy(item => item.Id)
            .ToListAsync(cancellationToken);

        logger.LogInformation("Returned {EventCount} events", events.Count);
        return events;
    }

    [HttpGet("{id:int}")]
    public async Task<ActionResult<Event>> GetEvent(int id, CancellationToken cancellationToken)
    {
        var eventItem = await dbContext.Event
            .AsNoTracking()
            .FirstOrDefaultAsync(item => item.Id == id, cancellationToken);

        if (eventItem is null)
        {
            logger.LogInformation("Event {EventId} was not found", id);
            return NotFound();
        }

        logger.LogInformation("Returned event {EventId}", id);
        return eventItem;
    }
}
