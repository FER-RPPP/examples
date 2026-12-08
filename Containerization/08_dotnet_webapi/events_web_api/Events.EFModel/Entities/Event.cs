using System;
using System.Collections.Generic;

namespace Events.EFModel.Entities;

public partial class Event
{
    public int Id { get; set; }

    public string Name { get; set; } = null!;

    public DateOnly EventDate { get; set; }

    public virtual ICollection<Registration> Registration { get; set; } = new List<Registration>();
}
